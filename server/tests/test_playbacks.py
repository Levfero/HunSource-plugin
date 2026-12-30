"""Who is watching what, and how much of it is allowed."""

import asyncio
import sqlite3
from datetime import datetime, timedelta
from types import SimpleNamespace

import pytest

from hunsource.areas.discovery import Findings, Quality, Source
from hunsource.areas.discovery._names import parse_quality
from hunsource.areas.engine import Limits, TorrentFile, read_torrent
from hunsource.areas.playback import Choice, Playback
from hunsource.areas.playback._history import History, Viewing
from hunsource.areas.preferences import Preferences, arrange, best_few
from hunsource.core.db import Database
from tests.browser import Admin
from tests.swarm import PIECE, Swarm, torrent_file

SERIES = "tt1234567"


@pytest.fixture
def pack(tmp_path, ncore):
    files = {f"Sorozat.S01E0{n}.mkv": 20 * PIECE for n in (1, 2, 3)}
    with Swarm(tmp_path / "seed", "Sorozat.S01", files) as swarm:
        ncore.add("1", swarm.torrent, imdb_id=SERIES)
        yield swarm


def token(server, episode: int) -> str:
    (stream,) = server.streams("series", f"{SERIES}:1:{episode}")
    return server.path(stream).rpartition("/")[2]


def test_administrator_sees_who_watches_what(run_server, pack):
    with run_server() as server:
        admin = Admin(server)
        assert admin("GET", "/playbacks") == {"playing": [], "watched": []}
        assert admin("GET", "/users")[0]["last_active_at"] is None
        path = server.path(server.streams("series", f"{SERIES}:1:2")[0])
        server.client.head(path)
        assert admin("GET", "/playbacks")["playing"] == []  # only asked for, not watched yet
        server.client.get(path, headers={"Range": f"bytes=0-{5 * PIECE - 1}"})
        state = admin("GET", "/playbacks")
        (playing,) = state["playing"]
        assert (playing["user"], playing["file"], playing["torrent"], playing["progress"]) == (
            "anna",
            "Sorozat.S01E02.mkv",
            "Sorozat.S01",
            0.25,
        )
    with run_server() as server:
        admin = Admin(server)
        admin("POST", "/users", 201, {"name": "bela"})
        state = admin("GET", "/playbacks")
        assert state["playing"] == []
        (watched,) = state["watched"]
        assert (watched["user"], watched["file"]) == ("anna", "Sorozat.S01E02.mkv")
        active = {user["name"]: user["last_active_at"] for user in admin("GET", "/users")}
        assert active == {"anna": watched["watched_at"], "bela": None}


def test_limit_counts_what_is_open_at_the_same_time(run_server, pack):
    """Switching to the next episode has to work even with a limit of one."""

    async def watch(playback: Playback, first: str, second: str) -> tuple[str, int, int]:
        async def start(which: str):
            media = await playback.open(which, None, viewer="1", max_streams=1)
            chunks = media.read()
            return chunks, len(await anext(chunks))

        episode, _ = await start(first)
        again, _ = await start(first)  # a player may have several connections for one video
        await again.aclose()
        try:
            await start(second)
            problem = ""
        except Exception as error:
            problem = str(error)
        other = await playback.open(second, None, viewer="2", max_streams=1)
        others = other.read()
        read = len(await anext(others))
        await others.aclose()
        await episode.aclose()
        following, size = await start(second)
        await following.aclose()
        return problem, read, size

    with run_server() as server:
        problem, other, following = server.call(
            watch, server.services.playback, token(server, 1), token(server, 2)
        )
        assert "legfeljebb 1 lejátszás" in problem
        assert other > 0
        assert following > 0


def test_limit_is_set_for_each_user(run_server, pack):
    with run_server() as server:
        admin = Admin(server)
        (anna,) = admin("GET", "/users")
        assert anna["max_streams"] is None
        change = {"name": "anna", "is_admin": True, "max_streams": 2, "max_age": None}
        assert admin("PUT", f"/users/{anna['id']}", 200, change)["max_streams"] == 2
        admin("PUT", f"/users/{anna['id']}", 422, change | {"max_streams": 0})


def test_speed_limits_are_applied_at_once_and_after_a_restart(run_server):
    def current(server) -> tuple[int, int, int]:
        settings = server.services.engine._session._session.get_settings()
        names = ("download_rate_limit", "upload_rate_limit", "connections_limit")
        return tuple(settings[name] for name in names)  # type: ignore[return-value]

    limits = {"download_mbps": 100, "upload_mbps": 8, "max_connections": 50}
    with run_server() as server:
        assert current(server) == (0, 0, Limits().max_connections)
        Admin(server)("PUT", "/settings/limits", 204, limits)
        assert current(server) == (12_500_000, 1_000_000, 50)
    with run_server() as server:
        assert current(server) == (12_500_000, 1_000_000, 50)
        assert Admin(server)("GET", "/settings")["limits"] == limits


def test_watched_torrents_of_an_earlier_version_still_count(tmp_path):
    path = tmp_path / "x.db"
    old = sqlite3.connect(path)
    old.executescript(
        """
        CREATE TABLE users (id VARCHAR NOT NULL PRIMARY KEY, is_admin BOOLEAN NOT NULL);
        CREATE TABLE watched (user_id VARCHAR NOT NULL, info_hash VARCHAR NOT NULL,
                              watched_at DATETIME NOT NULL, PRIMARY KEY (user_id, info_hash));
        INSERT INTO watched VALUES ('1', 'abc', '2026-12-01 10:00:00.000000');
        CREATE TABLE torrent_files (tracker_id VARCHAR NOT NULL, torrent_id VARCHAR NOT NULL, data BLOB);
        CREATE TABLE tracker_accounts (tracker_id VARCHAR NOT NULL PRIMARY KEY, username VARCHAR NOT NULL,
                                       password VARCHAR NOT NULL, totp_secret VARCHAR);
        CREATE TABLE watched_torrents (info_hash VARCHAR NOT NULL PRIMARY KEY, tracker_id VARCHAR NOT NULL,
                                       torrent_id VARCHAR NOT NULL, watched_at DATETIME NOT NULL,
                                       is_kept BOOLEAN NOT NULL DEFAULT 0);
        CREATE TABLE preferences (user_id VARCHAR NOT NULL PRIMARY KEY, value VARCHAR NOT NULL);
        INSERT INTO preferences VALUES
            ('default', '{"order":["language","resolution","seeders"],"hide_hdr":true}'),
            ('chosen', '{"order":["language","seeders"]}'), ('damaged', '{');
        PRAGMA user_version = 2;
        """
    )
    old.close()
    db = Database(path)
    db.prepare()

    async def ask() -> tuple[str | None, int]:
        history = History(db)
        return await history.last_used("1", {"abc", "def"}), len(await history.recent(10))

    assert asyncio.run(ask()) == ("abc", 0)
    db.close()
    with sqlite3.connect(path) as new:
        wanted = dict(new.execute("SELECT user_id, value FROM preferences").fetchall())
    new.close()
    # The default order has changed, and whoever had the earlier one gets the new one.
    assert Preferences.model_validate_json(wanted["default"]) == Preferences(hide_hdr=True)
    assert Preferences.model_validate_json(wanted["chosen"]).order == ("language", "seeders")


@pytest.mark.parametrize(
    ("name", "codec", "sound", "channels", "dolby_vision"),
    [
        ("Film.2024.2160p.WEB-DL.DDP5.1.Atmos.DV.HDR.H.265-X.mkv", "x265", "Atmos", "5.1", True),
        ("Film.1080p.BluRay.DTS-HD.MA.7.1.x264.mkv", "x264", "DTS-HD", "7.1", False),
        ("Film.1080p.BluRay.DTS.x264.HuN.mkv", "x264", "DTS", None, False),
        ("My.Neighbor.Totoro.1988.1080p.BluRay.DD2.0.x264.HuN.mkv", "x264", "DD", "2.0", False),
        ("[Csapat] Anime - 05 (BD 1080p HEVC FLAC).mkv", "x265", "FLAC", None, False),
        ("Film.2023.AV1.Opus.5.1.mkv", "AV1", None, "5.1", False),
        ("Film.TrueHD7.1.mkv", None, "TrueHD", "7.1", False),
        ("Film.E-AC-3.mkv", None, "DD+", None, False),
        ("Az.5.1.Hadosztaly.DVDRip.mkv", None, None, "5.1", False),  # the title cannot be told apart
        ("Sorozat.S05.1080p.mkv", None, None, None, False),
        ("Film.v15.1.mkv", None, None, None, False),
    ],
)
def test_details_of_the_quality(name, codec, sound, channels, dolby_vision):
    quality = parse_quality(name)
    found = (quality.codec, quality.sound, quality.channels, quality.dolby_vision)
    assert found == (codec, sound, channels, dolby_vision)


def test_list_tells_the_details(run_server, ncore, tmp_path):
    name = "Film.2160p.WEB-DL.DDP5.1.Atmos.DV.HUN.H.265"
    with Swarm(tmp_path / "seed", name, {f"{name}.mkv": PIECE}) as swarm:
        ncore.add("1", swarm.torrent, imdb_id=SERIES)
        with run_server() as server:
            (stream,) = server.streams("movie", SERIES)
            assert stream["name"] == "🟣 4K · DV\n────────────────"
            assert stream["description"].startswith(f"🎬 {name}.mkv\n")
            assert "WEB-DL · HEVC" in stream["description"]
            assert "Atmos 5.1" in stream["description"]


def test_codecs_can_be_hidden_and_only_the_best_shown():
    def source(number: int, resolution: int, codec: str) -> Source:
        quality = Quality(resolution, False, None, codec=codec)
        file = TorrentFile(0, "a", 1, 0)
        return Source("ncore", str(number), ("nCore",), str(number), file, number, quality)

    sources = (
        source(1, 1080, "x264"),
        source(2, 1080, "x265"),
        source(3, 720, "x264"),
        source(4, 1080, "AV1"),
    )
    wanted = Preferences(max_per_resolution=1, hidden_codecs=("AV1",))

    def best(downloaded: str | None) -> list[str]:
        shown = arrange(Findings(sources, ()), wanted).sources
        choices = [Choice(item, item.torrent_id == downloaded, last_used=False) for item in shown]
        choices.sort(key=lambda choice: not choice.downloaded)
        return [choice.source.torrent_id for choice in best_few(choices, wanted)]

    assert best(downloaded=None) == ["3", "2"]
    # What is already here must not be left out because others have more seeders.
    assert best(downloaded="1") == ["1", "3"]


def test_connection_still_counts_after_a_long_pause(run_server, monkeypatch):
    now = 1000.0
    clock = SimpleNamespace(monotonic=lambda: now)  # only for this module: the server needs the real one
    monkeypatch.setattr("hunsource.areas.playback._history.time", clock)
    torrent = read_torrent(torrent_file("Film", ["film.mkv"]))
    film, other = Viewing("1", torrent.info_hash, 0), Viewing("1", "other", 0)
    with run_server() as server:
        history = History(server.services.db)
        server.call(history.started, film, torrent, torrent.files[0])
        history.connected(film, 1)
        now += 3 * 3600  # paused, but the player keeps its connection
        server.call(history.started, film, torrent, torrent.files[0])
        history.connected(film, 1)
        history.connected(film, -1)
        assert history.others_open(other) == 1
        history.connected(film, -1)
        assert history.others_open(other) == 0


def test_user_is_active_until_the_end_of_a_long_film(run_server, monkeypatch):
    now = 1000.0
    clock = SimpleNamespace(monotonic=lambda: now)
    monkeypatch.setattr("hunsource.areas.playback._history.time", clock)
    start = datetime(2026, 12, 1)
    monkeypatch.setattr("hunsource.areas.playback._history.utc_now", lambda: start + timedelta(seconds=now))
    torrent = read_torrent(torrent_file("Film", ["film.mkv"]))
    film = Viewing("1", torrent.info_hash, 0)
    with run_server() as server:
        history = History(server.services.db)
        server.call(history.started, film, torrent, torrent.files[0])
        now += 2 * 3600
        history.read(film, PIECE, PIECE)  # over the same connection since the start
        now += 60
        assert server.call(history.last_active) == {"1": start + timedelta(seconds=1000 + 2 * 3600)}
