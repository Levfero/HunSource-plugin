"""Playing from TorBox."""

import time

import pytest

from hunsource.areas.engine import read_torrent
from hunsource.core.errors import TooMany
from tests.browser import Admin
from tests.fake_torbox import KEY, FakeTorBox
from tests.swarm import PIECE, Swarm

MOVIE = "tt1234567"


@pytest.fixture
def torbox(catalogs) -> FakeTorBox:
    fake = FakeTorBox()
    catalogs.sites["api.torbox.app"] = catalogs.sites["cdn.torbox.invalid"] = fake.handle
    return fake


@pytest.fixture
def movie(tmp_path, ncore):
    with Swarm(tmp_path / "seed", "Film.2024.1080p", {"film.mkv": 20 * PIECE}) as swarm:
        ncore.add("1", swarm.torrent, imdb_id=MOVIE, seeders=5)
        yield swarm


def info_hash(swarm: Swarm) -> str:
    return read_torrent(swarm.torrent).info_hash


def turn_on(server) -> None:
    server.call(server.services.cloud.set_key, KEY)


def wait_for(condition) -> None:
    deadline = time.monotonic() + 10
    while not condition():
        assert time.monotonic() < deadline
        time.sleep(0.02)


def test_nothing_is_asked_without_a_key(run_server, torbox, movie):
    torbox.stored[info_hash(movie)] = movie.contents
    with run_server() as server:
        (stream,) = server.streams("movie", MOVIE)
        assert "TorBox" not in stream["name"]
        assert server.client.get(server.path(stream)).content == movie.contents["film.mkv"]
    assert torbox.calls == []


def test_what_torbox_has_is_played_from_there(run_server, torbox, movie):
    torbox.stored[info_hash(movie)] = movie.contents
    content = movie.contents["film.mkv"]
    with run_server() as server:
        turn_on(server)
        (stream,) = server.streams("movie", MOVIE)
        assert "⚡ TorBox" in stream["name"]
        whole = server.client.get(server.path(stream))
        assert (whole.status_code, whole.content) == (200, content)
        part = server.client.get(server.path(stream), headers={"Range": f"bytes=100-{PIECE}"})
        assert (part.status_code, part.content) == (206, content[100 : PIECE + 1])
        assert not server.services.engine.has_torrent(info_hash(movie))
        assert [item["file"] for item in Admin(server)("GET", "/playbacks")["watched"]] == ["film.mkv"]
    assert movie.client_events == []  # the tracker counts nothing


def test_the_list_asks_torbox_only_once(run_server, torbox, movie):
    torbox.stored[info_hash(movie)] = movie.contents
    with run_server() as server:
        turn_on(server)
        server.prefer(min_seeders=100)  # the torrent only has 5
        torbox.calls.clear()
        for _ in range(3):
            (stream,) = server.streams("movie", MOVIE)
            assert "⚡ TorBox" in stream["name"]
        assert torbox.calls == ["/torrents/checkcached"]


def test_the_rest_comes_from_the_torrent_if_torbox_breaks_off(run_server, torbox, movie):
    torbox.stored[info_hash(movie)] = movie.contents
    torbox.breaks_after = 3 * PIECE + 5
    with run_server() as server:
        turn_on(server)
        (stream,) = server.streams("movie", MOVIE)
        assert server.client.get(server.path(stream)).content == movie.contents["film.mkv"]
        assert server.services.engine.has_torrent(info_hash(movie))


def test_limit_of_the_streams_holds_while_the_torrent_takes_over(
    run_server, torbox, tmp_path, ncore, monkeypatch
):
    """Looking at the disk takes seconds if it was asleep, and the user may start another video meanwhile."""
    with Swarm(tmp_path / "pack", "Sorozat.S01", {f"S01E0{n}.mkv": 20 * PIECE for n in (1, 2)}) as pack:
        ncore.add("1", pack.torrent, imdb_id=MOVIE)
        torbox.stored[info_hash(pack)] = pack.contents
        torbox.breaks_after = 3 * PIECE
        with run_server() as server:
            turn_on(server)
            streams = (server.streams("series", f"{MOVIE}:1:{n}")[0] for n in (1, 2))
            first, second = (server.path(stream).rpartition("/")[2] for stream in streams)
            playback, looks = server.services.playback, []

            async def look_at_the_disk() -> None:
                looks.append(1)
                with pytest.raises(TooMany):
                    await playback.open(second, None, viewer="1", max_streams=1)

            async def watch() -> bytes:
                media = await playback.open(first, None, viewer="1", max_streams=1)
                with monkeypatch.context() as disk:
                    disk.setattr(server.services.engine, "storage_problem", look_at_the_disk)
                    return b"".join([chunk async for chunk in media.read()])

            assert server.call(watch) == pack.contents["S01E01.mkv"]
            assert looks == [1]

            async def watch_the_next() -> None:  # nothing is left open, so this one may start
                await (await playback.open(second, None, viewer="1", max_streams=1)).read().aclose()

            server.call(watch_the_next)


def test_everything_works_while_torbox_is_down(run_server, torbox, movie):
    torbox.stored[info_hash(movie)] = movie.contents
    with run_server() as server:
        turn_on(server)
        torbox.is_down = True
        (stream,) = server.streams("movie", MOVIE)
        assert "TorBox" not in stream["name"]
        assert server.client.get(server.path(stream)).content == movie.contents["film.mkv"]
        assert torbox.calls.count("/torrents/checkcached") == 1


def test_full_storage_does_not_matter_for_torbox(run_server, torbox, movie):
    torbox.stored[info_hash(movie)] = movie.contents
    with run_server() as server:
        turn_on(server)
        user = server.call(server.services.accounts.by_api_key, server.api_key)
        server.limit_storage(user, 0)
        (stream,) = [s for s in server.streams("movie", MOVIE) if "url" in s]
        assert server.client.get(server.path(stream)).content == movie.contents["film.mkv"]


def test_what_the_list_did_not_find_starts_without_asking_again(run_server, torbox, movie):
    with run_server() as server:
        turn_on(server)
        (stream,) = server.streams("movie", MOVIE)
        torbox.calls.clear()
        assert server.client.get(server.path(stream)).status_code == 200
        assert torbox.calls == []


def test_an_old_link_finds_out_what_torbox_has(run_server, torbox, movie):
    """Players keep the links, and open them without asking for the list."""
    with run_server() as server:
        turn_on(server)
        (stream,) = server.streams("movie", MOVIE)
        torbox.stored[info_hash(movie)] = movie.contents
        turn_on(server)  # forgets what it knew, like a restart
        assert server.client.get(server.path(stream)).content == movie.contents["film.mkv"]
        assert not server.services.engine.has_torrent(info_hash(movie))


def test_what_was_deleted_from_the_account_is_added_again(run_server, torbox, tmp_path, monkeypatch):
    monkeypatch.setattr("hunsource.areas.cloud._service._REST_SECONDS", 0)
    with Swarm(tmp_path / "pack", "Sorozat.S01", {"e01.mkv": PIECE, "e02.mkv": 2 * PIECE}) as pack:
        torrent = read_torrent(pack.torrent)
        torbox.stored[torrent.info_hash] = pack.contents
        with run_server() as server:
            turn_on(server)
            cloud = server.services.cloud
            first, second = sorted(torrent.files, key=lambda file: file.name)
            assert server.call(cloud.find, torrent, first)
            torbox.deleted.add("0")
            assert server.call(cloud.find, torrent, second) is None  # the torrent takes over
            assert server.call(cloud.find, torrent, second)


def test_a_key_is_checked_before_it_is_saved(run_server, torbox):
    with run_server() as server:
        admin = Admin(server)
        for wrong in ("rossz", "ékezetes"):
            assert "nem fogadta el" in str(admin("PUT", "/settings/torbox", 400, {"api_key": wrong}))
        torbox.plan = 0
        assert "ingyenes" in str(admin("PUT", "/settings/torbox", 400, {"api_key": KEY}))
        torbox.is_down = True
        admin("PUT", "/settings/torbox", 503, {"api_key": KEY})
        assert not admin("GET", "/settings")["has_torbox_key"]
        torbox.plan, torbox.is_down = 1, False
        admin("PUT", "/settings/torbox", 204, {"api_key": KEY})
        settings = admin("GET", "/settings")
        assert settings["has_torbox_key"]
        assert KEY not in str(settings)
        admin("PUT", "/settings/torbox", 204, {"api_key": None})
        assert not admin("GET", "/settings")["has_torbox_key"]
