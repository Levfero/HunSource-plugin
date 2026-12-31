"""How the torrent engine behaves when the player pauses, seeks or disappears."""

import asyncio
import hashlib
import shutil
import time
from collections.abc import AsyncIterator, Callable
from contextlib import aclosing, asynccontextmanager
from pathlib import Path
from types import SimpleNamespace

import libtorrent as lt
import pytest

from hunsource.areas.engine import Connection, Direct, Engine, Proxy, _session, read_torrent
from hunsource.areas.engine._resume import ResumeFiles
from hunsource.areas.engine._session import TorrentSession
from hunsource.core.errors import Unavailable
from tests.swarm import _SETTINGS, PIECE, Swarm, listen_address

pytestmark = pytest.mark.anyio
SIZE = 60 * PIECE


@pytest.fixture
def swarm(tmp_path):
    with Swarm(tmp_path / "seed", "Film", {"film.mkv": SIZE}) as swarm:
        yield swarm


@pytest.fixture
async def engine(tmp_path, monkeypatch, swarm):  # the engine has to stop before the tracker
    # With a small read-ahead the test also reaches the point where no piece is wanted.
    monkeypatch.setattr("hunsource.areas.engine._engine._READ_AHEAD_BYTES", 4 * PIECE)
    engine = Engine(tmp_path / "data", listen_address())
    await engine.start()
    yield engine
    await engine.close()


async def read(engine: Engine, swarm: Swarm, start: int, end: int) -> bytes:
    async with asyncio.timeout(4):
        return b"".join([chunk async for chunk in engine.read(read_torrent(swarm.torrent), 0, start, end)])


@pytest.mark.parametrize("seconds", [1_700_000_000_000, 10**18])
def test_impossible_date_does_not_make_a_torrent_unreadable(seconds):
    info = {b"name": b"film.mkv", b"length": 5, b"piece length": PIECE, b"pieces": bytes(20)}
    torrent = read_torrent(lt.bencode({b"creation date": seconds, b"info": info}))
    assert torrent.name == "film.mkv"
    assert torrent.created_at is None


async def test_playback_continues_after_a_pause(engine, swarm):
    received = b""
    torrent = read_torrent(swarm.torrent)
    async with asyncio.timeout(8), aclosing(engine.read(torrent, 0, 0, SIZE - 1)) as chunks:
        async for chunk in chunks:
            received += chunk
            if len(received) == 2 * PIECE:
                await asyncio.sleep(2)  # meanwhile the read-ahead finishes and nothing is left to request
                assert swarm.uploaded <= 8 * PIECE
    assert received == swarm.contents["film.mkv"]


@pytest.mark.parametrize(
    ("setting", "value"), [("enable_incoming_utp", False), ("in_enc_policy", int(lt.enc_policy.pe_forced))]
)
async def test_picky_seeder_does_not_hold_up_the_start(tmp_path, monkeypatch, setting, value):
    monkeypatch.setitem(_SETTINGS, setting, value)
    with Swarm(tmp_path / "seed", "Film", {"film.mkv": SIZE}) as swarm:
        async with running(tmp_path / "data") as engine, asyncio.timeout(3):
            await read(engine, swarm, 0, 99)


def settings(engine: Engine) -> "lt.settings_pack":
    return engine._session._session.get_settings()


async def test_seeder_without_tcp_is_called_over_utp_in_the_end(tmp_path, monkeypatch):
    monkeypatch.setattr("hunsource.areas.engine._engine._RECONNECT_SECONDS", 0.5)
    monkeypatch.setitem(_SETTINGS, "enable_incoming_tcp", False)
    with Swarm(tmp_path / "seed", "Film", {"film.mkv": SIZE}) as swarm:
        async with running(tmp_path / "data") as engine:
            before = settings(engine)
            assert await read(engine, swarm, 0, 99) == swarm.contents["film.mkv"][:100]
            assert settings(engine) == before  # the next one starts calmly, with TCP


@pytest.mark.parametrize(
    ("network", "connection"), [(Direct(), Connection(utp=False)), (Proxy(9, "", ""), Connection())]
)
async def test_nobody_is_called_over_utp_where_it_is_not_allowed(tmp_path, network, connection):
    engine = Engine(tmp_path, listen_address())
    await engine.start(network, connection)
    engine._session.call_over_utp(True)
    assert not settings(engine).get("enable_outgoing_utp")
    await engine.close()


async def test_seek_after_an_idle_period_gets_data_at_once(engine, swarm):
    content = swarm.contents["film.mkv"]
    assert await read(engine, swarm, 0, 99) == content[:100]
    await asyncio.sleep(2)
    assert await read(engine, swarm, SIZE - 100, SIZE - 1) == content[-100:]


async def test_parallel_viewers_share_the_download(engine, swarm):
    content = swarm.contents["film.mkv"]
    results = await asyncio.gather(*(read(engine, swarm, 0, SIZE - 1) for _ in range(3)))
    assert results == [content] * 3
    assert swarm.uploaded <= SIZE + 2 * PIECE


async def test_leaving_viewer_stops_the_download_but_not_the_other_viewer(engine, swarm):
    torrent = read_torrent(swarm.torrent)
    leaving = engine.read(torrent, 0, 0, SIZE - 1)
    await anext(leaving)
    staying = asyncio.create_task(read(engine, swarm, 0, 10 * PIECE))
    await leaving.aclose()
    assert await staying == swarm.contents["film.mkv"][: 10 * PIECE + 1]
    await asyncio.sleep(0.5)
    assert swarm.uploaded <= 16 * PIECE


async def test_close_releases_a_waiting_viewer_without_freezing_the_program(tmp_path, swarm):
    swarm.stop_seeding()
    engine = Engine(tmp_path / "data", listen_address())
    await engine.start()
    waiting = asyncio.create_task(read(engine, swarm, 0, 10))
    await asyncio.sleep(0.2)
    async with asyncio.timeout(2):
        await engine.close()
    with pytest.raises(asyncio.CancelledError):
        await waiting


async def test_tracker_hears_when_the_download_starts_and_stops(tmp_path, swarm):
    engine = Engine(tmp_path / "data", listen_address())
    await engine.start()
    await read(engine, swarm, 0, 10)
    await engine.close()
    assert (swarm.client_events[0], swarm.client_events[-1]) == ("started", "stopped")


@asynccontextmanager
async def running(data_dir: Path) -> AsyncIterator[Engine]:
    engine = Engine(data_dir, listen_address())
    await engine.start()
    try:
        yield engine
    finally:
        await engine.close()


async def until(condition: Callable[[], bool]) -> None:
    async with asyncio.timeout(6):
        while not condition():  # noqa: ASYNC110 - the state belongs to another client
            await asyncio.sleep(0.02)


async def test_downloaded_data_is_seeded_again_after_a_restart(tmp_path, swarm):
    async with running(tmp_path / "data") as engine:
        await read(engine, swarm, 0, SIZE - 1)
    swarm.stop_seeding()
    async with running(tmp_path / "data"):  # nobody reads here, the program has only started
        with swarm.leecher(tmp_path / "leecher") as other:
            await until(lambda: other.status().is_seeding)
    assert (tmp_path / "leecher/Film/film.mkv").read_bytes() == swarm.contents["film.mkv"]


async def test_half_watched_video_continues_after_a_restart(tmp_path, swarm):
    async with running(tmp_path / "data") as engine:
        await read(engine, swarm, 0, 20 * PIECE - 1)
        (stored,) = engine.torrents()
        assert 20 * PIECE <= stored.size < SIZE
    before = swarm.uploaded
    async with running(tmp_path / "data") as engine:
        await asyncio.sleep(0.5)  # meanwhile it has introduced itself to the seeder as upload-only
        assert swarm.uploaded == before  # nothing is downloaded until someone watches it
        assert await read(engine, swarm, 0, SIZE - 1) == swarm.contents["film.mkv"]
    assert swarm.uploaded - before <= SIZE - 20 * PIECE  # existing data was not downloaded again


async def test_whole_torrent_is_downloaded_without_a_viewer_even_after_a_restart(tmp_path, monkeypatch):
    monkeypatch.setattr("hunsource.areas.engine._engine._KEEP_PEERS_SECONDS", 0.1)
    monkeypatch.setattr("hunsource.areas.engine._engine._MAINTENANCE_SECONDS", 0.1)
    with Swarm(tmp_path / "seed", "Film", {"film.mkv": SIZE}, first_bytes=20 * PIECE) as swarm:
        async with running(tmp_path / "data") as engine:
            viewer = engine.read(read_torrent(swarm.torrent), 0, 0, SIZE - 1, whole=True)
            await anext(viewer)
            await viewer.aclose()  # leaves while most of the requested pieces are still missing
            await until(lambda: engine.torrents()[0].size == 20 * PIECE)
        await asyncio.to_thread(swarm.complete)
        async with running(tmp_path / "data") as engine:
            await until(lambda: engine.torrents()[0].size == SIZE)
            await until(lambda: swarm.seed_connections == 0)  # once complete, it lets the seeders go


async def test_rest_of_a_torrent_follows_if_it_is_wanted_later(tmp_path, swarm, monkeypatch):
    monkeypatch.setattr("hunsource.areas.engine._engine._KEEP_PEERS_SECONDS", 0.1)
    monkeypatch.setattr("hunsource.areas.engine._engine._MAINTENANCE_SECONDS", 0.1)
    async with running(tmp_path / "data") as engine:
        await read(engine, swarm, 0, 10)
        await until(lambda: swarm.seed_connections == 0)  # by now it only seeds
        async for _ in engine.read(read_torrent(swarm.torrent), 0, 0, 10, whole=True):
            pass
        await until(lambda: engine.torrents()[0].size == SIZE)


async def test_shutdown_waits_for_a_save_that_has_begun(tmp_path, swarm, monkeypatch):
    """Two at the same time would write the same unfinished file."""
    monkeypatch.setattr("hunsource.areas.engine._engine._MAINTENANCE_SECONDS", 0.05)
    save, writing, most = ResumeFiles.save, 0, 0

    def slow_save(files: ResumeFiles, info_hash: str, data: bytes) -> None:
        nonlocal writing, most
        writing += 1
        most = max(most, writing)
        time.sleep(0.3)
        save(files, info_hash, data)
        writing -= 1

    async with running(tmp_path / "data") as engine:
        await read(engine, swarm, 0, 10)
        monkeypatch.setattr(ResumeFiles, "save", slow_save)
        await until(lambda: writing == 1)  # the regular one, in the background
    assert most == 1


async def test_started_torrent_survives_a_crash(tmp_path, swarm):
    async with running(tmp_path / "data") as engine:
        await read(engine, swarm, 0, 10)
        shutil.copytree(tmp_path / "data", tmp_path / "crashed")  # as if the machine had stopped here
    async with running(tmp_path / "crashed") as engine:
        assert [torrent.name for torrent in engine.torrents()] == ["Film"]


async def test_damaged_state_file_does_not_stop_the_others(tmp_path, swarm):
    async with running(tmp_path / "data") as engine:
        await read(engine, swarm, 0, 10)
    (tmp_path / "data/torrents/0000.resume").write_bytes(b"nem bencode")
    async with running(tmp_path / "data") as engine:
        assert len(engine.torrents()) == 1


async def test_unwatched_torrent_lets_the_seeders_go_and_can_be_watched_again(tmp_path, swarm, monkeypatch):
    monkeypatch.setattr("hunsource.areas.engine._engine._KEEP_PEERS_SECONDS", 0.3)
    monkeypatch.setattr("hunsource.areas.engine._engine._MAINTENANCE_SECONDS", 0.1)
    async with running(tmp_path / "data") as engine:
        await read(engine, swarm, 0, 10)
        assert swarm.seed_connections == 1
        await until(lambda: swarm.seed_connections == 0)
        assert await read(engine, swarm, SIZE - 100, SIZE - 1) == swarm.contents["film.mkv"][-100:]


async def test_playback_recovers_when_every_connection_was_lost(tmp_path, swarm, monkeypatch):
    monkeypatch.setattr("hunsource.areas.engine._engine._RECONNECT_SECONDS", 0.5)
    monkeypatch.setattr("hunsource.areas.engine._engine._READ_AHEAD_BYTES", 4 * PIECE)
    async with running(tmp_path / "data") as engine:
        received = b""
        chunks = engine.read(read_torrent(swarm.torrent), 0, 0, SIZE - 1)
        async with asyncio.timeout(4), aclosing(chunks):
            async for chunk in chunks:
                received += chunk
                if len(received) == 2 * PIECE:
                    await asyncio.sleep(0.5)  # the player is paused, and every requested piece arrives
                    await asyncio.to_thread(swarm.stop_seeding)
                    await asyncio.to_thread(swarm.resume_seeding)
        assert received == swarm.contents["film.mkv"]


async def test_close_does_not_wait_for_a_long_file_check(tmp_path, swarm, monkeypatch):
    async with running(tmp_path / "data") as engine:
        await read(engine, swarm, 0, 10)
    handle = TorrentSession._handle_torrent

    def endless_check(self: TorrentSession, alert: lt.torrent_alert, info_hash: str) -> None:
        if not isinstance(alert, lt.torrent_checked_alert):
            handle(self, alert, info_hash)

    monkeypatch.setattr(TorrentSession, "_handle_torrent", endless_check)
    async with asyncio.timeout(3), running(tmp_path / "data") as engine:
        waiting = asyncio.create_task(read(engine, swarm, 0, SIZE - 1))
        await asyncio.sleep(0.2)
    with pytest.raises((asyncio.CancelledError, Unavailable)):
        await waiting


async def test_removing_deletes_everything_but_never_under_a_viewer(tmp_path, swarm, monkeypatch):
    async with running(tmp_path / "data") as engine:
        info_hash = read_torrent(swarm.torrent).info_hash
        async with aclosing(engine.read(read_torrent(swarm.torrent), 0, 0, SIZE - 1)) as viewer:
            await anext(viewer)
            monkeypatch.setattr("hunsource.areas.engine._engine._KEEP_PEERS_SECONDS", 0)
            assert not await engine.remove(info_hash)
        assert await engine.remove(info_hash)
        assert engine.torrents() == []
        assert [path for path in (tmp_path / "data").rglob("*") if path.is_file()] == []
        assert not await engine.remove(info_hash)
        # The same torrent can be started again later.
        assert await read(engine, swarm, 0, 99) == swarm.contents["film.mkv"][:100]


async def test_torrents_with_the_same_name_keep_their_own_files(tmp_path, swarm, monkeypatch):
    monkeypatch.setattr("hunsource.areas.engine._engine._KEEP_PEERS_SECONDS", 0)
    with Swarm(tmp_path / "seed2", "Film", {"film.mkv": SIZE}, salt="másik kiadás") as other:
        async with running(tmp_path / "data") as engine:
            for source in (swarm, other):
                assert await read(engine, source, 0, SIZE - 1) == source.contents["film.mkv"]
            swarm.stop_seeding()
            assert await engine.remove(read_torrent(other.torrent).info_hash)
            assert await read(engine, swarm, 0, SIZE - 1) == swarm.contents["film.mkv"]


def test_free_space_is_that_of_the_disk_with_the_downloads(tmp_path, monkeypatch):
    asked: list[Path] = []

    def disk_usage(path: Path) -> SimpleNamespace:
        asked.append(path)
        return SimpleNamespace(free=1)

    monkeypatch.setattr("shutil.disk_usage", disk_usage)
    engine = Engine(tmp_path, "127.0.0.1:0")
    assert engine.free_space() == 1  # nothing has been downloaded yet
    (tmp_path / "downloads").mkdir()
    engine.free_space()
    assert asked == [tmp_path, tmp_path / "downloads"]


async def test_lost_events_do_not_stop_the_playback(tmp_path, monkeypatch):
    """With hundreds of torrents, libtorrent has more to tell at the start than what fits in its queue."""
    settings = _session.session_settings
    monkeypatch.setattr(_session, "session_settings", lambda *args: settings(*args) | {"alert_queue_size": 1})
    source = tmp_path / "source"
    source.mkdir()
    engine = Engine(tmp_path / "data", listen_address())
    torrents = []
    for number in range(60):
        name, content = f"{number}.mkv", number.to_bytes() * 1000
        (source / name).write_bytes(content)
        info = {b"name": name.encode(), b"piece length": PIECE, b"length": len(content), b"private": 1}
        info[b"pieces"] = hashlib.sha1(content).digest()
        torrent = read_torrent(lt.bencode({b"info": info}))
        torrents.append((torrent, content))
        engine.adopt(torrent, None, source, whole=False)
    await engine.start()
    await asyncio.sleep(0.5)
    engine._session._session.apply_settings({"alert_queue_size": 1000})
    try:
        async with asyncio.timeout(5):
            for torrent, content in torrents:
                assert b"".join([chunk async for chunk in engine.read(torrent, 0, 0, 999)]) == content
    finally:
        await engine.close()
