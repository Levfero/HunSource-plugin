"""What is downloaded before the player asks for it, from a real torrent."""

import time
from collections.abc import Callable

import pytest

from tests.swarm import PIECE, Swarm

SERIES = "tt1234567"
EPISODE = 20 * PIECE


@pytest.fixture(autouse=True)
def small_parts(monkeypatch):
    monkeypatch.setattr("hunsource.areas.playback._preload._END_BYTES", PIECE)
    monkeypatch.setattr("hunsource.areas.playback._preload._BEGINNING_BYTES", 2 * PIECE)
    monkeypatch.setattr("hunsource.areas.playback._service._MIN_WATCHED_BYTES", 4 * PIECE)


@pytest.fixture
def pack(tmp_path, ncore):
    files = {
        "Sorozat.S01E01.mkv": EPISODE,
        "Sorozat.S01E02.mkv": EPISODE,
        "Sorozat.S01E02.hun.srt": PIECE,
        "Sorozat.S01E03.mkv": EPISODE,
    }
    with Swarm(tmp_path / "seed", "Sorozat.S01.1080p", files) as swarm:
        ncore.add("1", swarm.torrent, imdb_id=SERIES)
        yield swarm


class Viewer:
    def __init__(self, server) -> None:
        self._server = server

    def watch(self, episode: int, first: int = 0, last: int = EPISODE - 1) -> bytes:
        (stream,) = self._server.streams("series", f"{SERIES}:1:{episode}")
        headers = {"Range": f"bytes={first}-{last}"}
        response = self._server.client.get(self._server.path(stream), headers=headers)
        assert response.status_code == 206
        return response.content

    def pieces_after_preload(self) -> int:
        """How many pieces are on the disk once nothing is being loaded."""
        wait_until(lambda: not self._server.services.playback._preloader._tasks)
        (torrent,) = self._server.services.engine.torrents()
        return torrent.size // PIECE


def wait_until(condition: Callable[[], bool]) -> None:
    deadline = time.monotonic() + 10
    while not condition():
        assert time.monotonic() < deadline
        time.sleep(0.02)


def test_end_of_the_video_is_loaded_as_soon_as_it_starts(run_server, pack):
    with run_server() as server:
        viewer = Viewer(server)
        viewer.watch(1, 0, 9)
        assert viewer.pieces_after_preload() == 2
        pack.stop_seeding()
        assert viewer.watch(1, EPISODE - PIECE) == pack.contents["Sorozat.S01E01.mkv"][-PIECE:]


def test_seeking_does_not_load_the_end(run_server, pack):
    with run_server() as server:
        viewer = Viewer(server)
        viewer.watch(1, 5 * PIECE, 5 * PIECE + 9)
        assert viewer.pieces_after_preload() == 1


def test_next_episode_starts_without_the_network(run_server, pack):
    with run_server() as server:
        viewer = Viewer(server)
        viewer.watch(1)
        # The first episode; the beginning, the end and the subtitle of the second; nothing of the third.
        assert viewer.pieces_after_preload() == 20 + 2 + 1 + 1
        pack.stop_seeding()
        second = pack.contents["Sorozat.S01E02.mkv"]
        assert viewer.watch(2, 0, 2 * PIECE - 1) == second[: 2 * PIECE]
        assert viewer.watch(2, EPISODE - PIECE) == second[-PIECE:]


def test_next_episode_preload_can_be_turned_off(run_server, pack):
    with run_server() as server:
        server.prefer(preload_next=False)
        viewer = Viewer(server)
        viewer.watch(1)
        assert viewer.pieces_after_preload() == 20


def test_next_episode_waits_until_this_one_is_downloaded(run_server, pack):
    with run_server() as server:
        viewer = Viewer(server)
        viewer.watch(1, 0, 15 * PIECE - 1)
        assert viewer.pieces_after_preload() == 15 + 1
        # The rest is asked for in small parts, as some players do.
        for piece in range(15, 19):
            viewer.watch(1, piece * PIECE, (piece + 1) * PIECE - 1)
        assert viewer.pieces_after_preload() == 20 + 4


def test_looking_into_the_end_does_not_load_the_next_episode(run_server, pack):
    with run_server() as server:
        viewer = Viewer(server)
        viewer.watch(1, 0, 9)
        viewer.watch(1, EPISODE - PIECE)
        assert viewer.pieces_after_preload() == 2


def test_last_episode_starts_nothing(run_server, pack, ncore):
    with run_server() as server:
        viewer = Viewer(server)
        viewer.watch(3)
        assert viewer.pieces_after_preload() == 20


def test_missing_seeder_only_costs_the_preload(run_server, tmp_path, ncore, monkeypatch, caplog):
    monkeypatch.setattr("hunsource.areas.playback._preload._TIMEOUT_SECONDS", 0.3)
    caplog.set_level("INFO")
    files = {"Sorozat.S01E01.mkv": EPISODE}
    with Swarm(tmp_path / "seed", "Sorozat.S01E01", files, first_bytes=5 * PIECE) as swarm:
        ncore.add("1", swarm.torrent, imdb_id=SERIES)
        with run_server() as server:
            viewer = Viewer(server)
            expected = swarm.contents["Sorozat.S01E01.mkv"][: 5 * PIECE]
            assert viewer.watch(1, 0, 5 * PIECE - 1) == expected
            assert viewer.pieces_after_preload() == 5
    assert "Az előtöltés nem sikerült" in caplog.text


def test_running_preload_does_not_delay_the_shutdown(run_server, tmp_path, ncore):
    files = {"Sorozat.S01E01.mkv": EPISODE}
    with Swarm(tmp_path / "seed", "Sorozat.S01E01", files, first_bytes=5 * PIECE) as swarm:
        ncore.add("1", swarm.torrent, imdb_id=SERIES)
        with run_server() as server:
            Viewer(server).watch(1, 0, 9)
            assert server.services.playback._preloader._tasks
            started = time.monotonic()
    assert time.monotonic() - started < 5
