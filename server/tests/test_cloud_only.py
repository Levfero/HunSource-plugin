"""Users who may not download from some trackers, or from any: they only get what TorBox has."""

import asyncio
from typing import Any, cast

import pytest

from hunsource.adapters.reach import find_for
from hunsource.areas.accounts import Rights, User
from hunsource.areas.discovery import Findings, Quality, Source
from hunsource.areas.engine import TorrentFile, read_torrent
from hunsource.areas.metadata import MediaId
from tests.browser import Admin
from tests.fake_torbox import KEY, FakeTorBox
from tests.swarm import PIECE, Swarm, torrent_file

MOVIE = "tt1234567"


@pytest.fixture
def torbox(catalogs) -> FakeTorBox:
    fake = FakeTorBox()
    catalogs.sites["api.torbox.app"] = catalogs.sites["cdn.torbox.invalid"] = fake.handle
    return fake


@pytest.fixture
def movie(tmp_path, ncore):
    files = {"film.mkv": 20 * PIECE, "film.hun.srt": 100}
    with Swarm(tmp_path / "seed", "Film.2024.1080p", files) as swarm:
        ncore.add("1", swarm.torrent, imdb_id=MOVIE, seeders=5)
        yield swarm


def info_hash(swarm: Swarm) -> str:
    return read_torrent(swarm.torrent).info_hash


def restrict(server, *, key: bool = True, trackers: tuple[str, ...] = (), uses_cloud: bool = True) -> None:
    """The user of the test may only use these trackers."""
    if key:
        server.call(server.services.cloud.set_key, KEY)
    user = server.call(server.services.accounts.by_api_key, server.api_key)
    rights = Rights(allowed_trackers=trackers, uses_cloud=uses_cloud)
    server.call(server.services.accounts.change, user.id, user.name, rights)


def test_plays_what_torbox_has_and_downloads_nothing(run_server, torbox, movie):
    torbox.stored[info_hash(movie)] = movie.contents
    with run_server() as server:
        restrict(server)
        (stream,) = server.streams("movie", MOVIE, include_storage=True)  # the storage is not theirs
        assert "⚡ TorBox" in stream["name"]
        assert server.client.get(server.path(stream)).content == movie.contents["film.mkv"]
        (subtitle, *_) = stream["subtitles"]
        assert server.client.get(server.local(subtitle["url"])).status_code == 200
        kodi = server.client.get(f"/api/{server.api_key}/kodi/imdb/{MOVIE}/streams").json()
        assert len(kodi["streams"]) == 1
        assert not server.services.engine.has_torrent(info_hash(movie))
    assert movie.client_events == []


def test_what_torbox_lacks_is_not_shown(run_server, torbox, movie):
    with run_server() as server:
        restrict(server)
        (note,) = server.streams("movie", MOVIE)
        assert "url" not in note
        assert "nem játszható le a TorBoxról" in note["description"]


def test_nothing_starts_a_download(run_server, torbox, movie):
    """Not even a link from before the restriction, or TorBox breaking off in the middle."""
    with run_server() as server:
        (stream,) = server.streams("movie", MOVIE)
        restrict(server)
        path, subtitle = server.path(stream), server.local(stream["subtitles"][0]["url"])
        for method, address in (("GET", path), ("HEAD", path), ("GET", subtitle), ("HEAD", subtitle)):
            assert server.client.request(method, address).status_code == 403
        assert server.client.get(f"/api/{server.api_key}/torrent/ncore/1.torrent").status_code == 403
        torznab = server.client.get(
            "/api/torznab", params={"t": "search", "q": "film", "apikey": server.api_key}
        )
        assert "<item>" not in torznab.text

        torbox.stored[info_hash(movie)] = movie.contents
        restrict(server)  # forgets what it knew
        torbox.breaks_after = 3 * PIECE
        with pytest.raises(RuntimeError, match="response already started"):
            server.client.get(path)
        assert not server.services.engine.has_torrent(info_hash(movie))
    assert movie.client_events == []


def test_what_is_on_the_disk_still_comes_from_torbox(run_server, torbox, movie):
    """Its tracker would count the upload, and the user has nothing to do with that tracker."""
    with run_server() as server:
        (stream,) = server.streams("movie", MOVIE)
        assert server.client.get(server.path(stream)).status_code == 200
        assert server.services.engine.has_torrent(info_hash(movie))
        restrict(server)
        assert server.client.get(server.path(stream)).status_code == 403
        torbox.stored[info_hash(movie)] = movie.contents
        restrict(server)
        (stream,) = server.streams("movie", MOVIE)
        assert "⚡ TorBox" in stream["name"]
        torbox.calls.clear()
        assert server.client.get(server.path(stream)).content == movie.contents["film.mkv"]
        assert "/torrents/requestdl" in torbox.calls


def test_search_by_name_only_lists_what_can_be_played(run_server, torbox, movie, ncore):
    ncore.add("2", torrent_file("Film.2024.720p", ["film.mkv"]), imdb_id=MOVIE, seeders=9)
    torbox.stored[info_hash(movie)] = movie.contents
    with run_server() as server:
        restrict(server)
        base = f"/api/{server.api_key}/stremio"
        (found,) = server.client.get(f"{base}/catalog/movie/search/search=film.json").json()["metas"]
        assert found["id"] == "hunsource:ncore:1"
        assert server.client.get(f"{base}/meta/movie/hunsource:ncore:1.json").status_code == 200
        assert server.client.get(f"{base}/meta/movie/hunsource:ncore:2.json").status_code == 403
        assert "url" in server.streams("movie", "hunsource:ncore:1")[0]
        assert "url" not in server.streams("movie", "hunsource:ncore:2")[0]


@pytest.mark.parametrize("rights", [{"key": False}, {"uses_cloud": False}])
def test_without_torbox_no_tracker_means_nothing(run_server, torbox, movie, rights):
    torbox.stored[info_hash(movie)] = movie.contents
    with run_server() as server:
        (stream,) = server.streams("movie", MOVIE)
        restrict(server, **rights)
        (note,) = server.streams("movie", MOVIE)
        assert "Nincs engedélyezett tracker" in note["description"]
        assert server.client.get(server.path(stream)).status_code == 403
    assert "/torrents/createtorrent" not in torbox.calls


def test_torbox_can_be_turned_off_for_a_user(run_server, torbox, movie):
    """Then everything comes from the trackers that they may use."""
    torbox.stored[info_hash(movie)] = movie.contents
    with run_server() as server:
        restrict(server, trackers=("ncore",), uses_cloud=False)
        (stream,) = server.streams("movie", MOVIE)
        assert "TorBox" not in stream["name"]
        assert server.client.get(server.path(stream)).content == movie.contents["film.mkv"]
        assert server.services.engine.has_torrent(info_hash(movie))
        assert not [call for call in torbox.calls if call.startswith("/torrents")]


def test_administrators_decide_it(run_server, torbox):
    with run_server() as server:
        admin = Admin(server)
        user = admin("POST", "/users", 201, {"name": "bela"})
        assert user["uses_cloud"]  # so an update takes nothing away
        changed = admin(
            "PUT", f"/users/{user['id']}", 200, user | {"uses_cloud": False, "allowed_trackers": []}
        )
        assert (changed["uses_cloud"], changed["allowed_trackers"]) == (False, [])
        assert not server.call(server.services.accounts.get, user["id"]).uses_cloud


def test_the_other_trackers_only_add_to_what_the_user_has():
    """The same torrent may be on both kinds of tracker: then it stays the one that can be downloaded."""

    def source(tracker_id: str, info_hash: str) -> Source:
        file = TorrentFile(0, "film.mkv", 1000, 0)
        quality = Quality(1080, hdr=False, source=None)
        return Source(tracker_id, "1", (tracker_id,), info_hash, file, seeders=1, quality=quality)

    own, both = source("ncore", "a"), source("ncore", "b")
    merged, cached, lacking = source("other", "b"), source("other", "c"), source("other", "d")

    class Stub:
        async def find(self, media_id: MediaId, *, max_age: int | None, allowed_trackers=None) -> Findings:
            assert max_age == 12
            return Findings((own, both) if allowed_trackers else (own, merged, cached, lacking), ())

        def may_use_cloud(self, user: User) -> bool:
            return user.uses_cloud

        async def in_cloud(self, user: User, found: list[Source]) -> frozenset[str]:
            return frozenset({"c"})

    def found(**rights: Any) -> tuple[Source, ...]:
        user = User("1", "bela", "kulcs", max_age=12, **rights)
        stub = cast("Any", Stub())
        findings = asyncio.run(find_for(user, MediaId("imdb", MOVIE), stub, stub))
        assert findings.problems == ()
        return findings.sources

    assert found(allowed_trackers=("ncore",)) == (own, both, cached)
    assert found(allowed_trackers=("ncore",), uses_cloud=False) == (own, both)
    assert found(allowed_trackers=()) == (cached,)
    assert found() == (own, merged, cached, lacking)
