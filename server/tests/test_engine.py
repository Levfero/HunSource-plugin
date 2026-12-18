"""A torrentmotor viselkedése, amikor a lejátszó szünetel, ugrik vagy eltűnik."""

import asyncio
from contextlib import aclosing

import pytest

from stremhu.areas.engine import Engine, read_torrent
from tests.swarm import PIECE, Swarm

pytestmark = pytest.mark.anyio
SIZE = 60 * PIECE


@pytest.fixture
def swarm(tmp_path):
    with Swarm(tmp_path / "seed", "Film", {"film.mkv": SIZE}) as swarm:
        yield swarm


@pytest.fixture
async def engine(tmp_path, monkeypatch):
    # Kis előretöltéssel a teszt is eljut oda, hogy nincs több kért darab.
    monkeypatch.setattr("stremhu.areas.engine._engine._READ_AHEAD_BYTES", 4 * PIECE)
    engine = Engine(tmp_path / "data", "127.0.0.1:0")
    await engine.start()
    yield engine
    await engine.close()


async def read(engine: Engine, swarm: Swarm, start: int, end: int) -> bytes:
    async with asyncio.timeout(4):
        return b"".join([chunk async for chunk in engine.read(read_torrent(swarm.torrent), 0, start, end)])


async def test_playback_continues_after_a_pause(engine, swarm):
    received = b""
    torrent = read_torrent(swarm.torrent)
    async with asyncio.timeout(8), aclosing(engine.read(torrent, 0, 0, SIZE - 1)) as chunks:
        async for chunk in chunks:
            received += chunk
            if len(received) == 2 * PIECE:
                await asyncio.sleep(2)  # közben az előretöltés elkészül, és nincs mit kérni
                assert swarm.uploaded <= 8 * PIECE
    assert received == swarm.contents["film.mkv"]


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
    engine = Engine(tmp_path / "data", "127.0.0.1:0")
    await engine.start()
    waiting = asyncio.create_task(read(engine, swarm, 0, 10))
    await asyncio.sleep(0.2)
    async with asyncio.timeout(2):
        await engine.close()
    with pytest.raises(asyncio.CancelledError):
        await waiting


async def test_tracker_hears_when_the_download_starts_and_stops(tmp_path, swarm):
    engine = Engine(tmp_path / "data", "127.0.0.1:0")
    await engine.start()
    await read(engine, swarm, 0, 10)
    await engine.close()
    assert (swarm.client_events[0], swarm.client_events[-1]) == ("started", "stopped")
