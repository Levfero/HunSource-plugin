import asyncio
import logging
import shutil
import time
from collections.abc import AsyncGenerator, Coroutine
from dataclasses import dataclass, field
from pathlib import Path
from weakref import WeakValueDictionary

import libtorrent as lt

from stremhu.areas.engine._metadata import Torrent
from stremhu.areas.engine._pieces import PieceReader
from stremhu.areas.engine._resume import ResumeFiles
from stremhu.areas.engine._session import TorrentSession
from stremhu.core.errors import Unavailable
from stremhu.core.log import describe

logger = logging.getLogger(__name__)

# Ennyi adatot kérünk előre a lejátszás mögé, határidővel.
_READ_AHEAD_BYTES = 32 * 1024 * 1024
_MIN_READ_AHEAD_PIECES = 4
_DEADLINE_STEP_MS = 300
_CHUNK_BYTES = 1024 * 1024
_SKIP, _WANT = 0, 1  # a libtorrent darabprioritásai

# Ennyi ideig tartjuk a seederekkel a kapcsolatot az utolsó olvasás után: tekerés, szünet, következő rész.
_KEEP_PEERS_SECONDS = 60
_MAINTENANCE_SECONDS = 60
_RECONNECT_SECONDS = 10
_PIECE_SECONDS = 120
_PLAYING_CONNECTIONS, _SEEDING_CONNECTIONS = 150, 20


@dataclass(frozen=True, slots=True)
class StoredTorrent:
    """A motorban lévő torrent, kívülről nézve."""

    info_hash: str
    name: str
    size: int  # ennyi van belőle a lemezen
    in_use: bool


@dataclass(slots=True)
class _Loaded:
    """A torrent két állapota közt csak a `_readd` vált: `playing`, amíg nézik, különben csak seedel."""

    handle: "lt.torrent_handle | None"  # újrafelvétel közben nincs
    playing: bool
    last_read: float
    # Futó olvasásonként az előre kért darabok; ami egyikben sincs benne, az nem töltődik.
    windows: dict[object, range] = field(default_factory=dict)

    @property
    def in_use(self) -> bool:
        return bool(self.windows) or time.monotonic() - self.last_read < _KEEP_PEERS_SECONDS


class Engine:
    """Letölti, amit néznek, és seedeli, amit letöltött. A `start` és a `close` között használható."""

    def __init__(self, data_dir: Path, listen: str) -> None:
        self._downloads_dir = data_dir / "downloads"
        self._resume = ResumeFiles(data_dir / "torrents")
        self._pieces = PieceReader()
        self._session = TorrentSession(listen, self._pieces)
        self._loaded: dict[str, _Loaded] = {}
        # Egy torrent felvétele, mentése és törlése nem érhet össze.
        self._locks: WeakValueDictionary[str, asyncio.Lock] = WeakValueDictionary()
        self._tasks: set[asyncio.Task[object]] = set()

    async def start(self) -> None:
        await self._session.start()
        for info_hash, data in await asyncio.to_thread(lambda: list(self._resume.load_all())):
            try:
                handle = self._add(info_hash, lt.read_resume_data(data), wanted=None)
            except Exception as error:
                logger.error("Nem folytatható torrent: %s %s", info_hash, describe(error))
                continue
            self._loaded[info_hash] = _Loaded(handle, playing=False, last_read=float("-inf"))
        logger.info("Folytatott torrentek: %d", len(self._loaded))
        self._maintenance = asyncio.create_task(self._maintain(), name="torrent-maintenance")

    async def close(self) -> None:
        self._maintenance.cancel()
        self._session.stop_waiting()
        await self._pieces.close()
        await asyncio.gather(self._maintenance, *self._tasks, return_exceptions=True)
        await asyncio.gather(*(self._save(info_hash) for info_hash in list(self._loaded)))
        await self._session.close()
        self._loaded.clear()

    def torrents(self) -> list[StoredTorrent]:
        found: list[StoredTorrent] = []
        for info_hash, loaded in self._loaded.items():
            if loaded.handle is not None:
                status = loaded.handle.status()
                found.append(StoredTorrent(info_hash, status.name, status.total_done, loaded.in_use))
        return found

    async def remove(self, info_hash: str) -> bool:
        """Törli a torrentet a letöltött adatokkal együtt. Amit éppen néznek, azt nem bántja."""
        return await self._uninterrupted(self._remove(info_hash))

    async def _remove(self, info_hash: str) -> bool:
        async with self._lock(info_hash):
            loaded = self._loaded.get(info_hash)
            if loaded is None or loaded.handle is None or loaded.in_use:
                return False
            del self._loaded[info_hash]
            self._pieces.detach(info_hash)
            # Az állapotfájl megy előbb: félbeszakadt törlés után se jöjjön vissza a torrent.
            await asyncio.to_thread(self._resume.delete, info_hash)
            await self._session.remove(info_hash, loaded.handle, delete_files=True)
            await asyncio.to_thread(shutil.rmtree, self._downloads_dir / info_hash, ignore_errors=True)
            return True

    async def read(self, torrent: Torrent, file_index: int, start: int, end: int) -> AsyncGenerator[bytes]:
        """A fájl bájtjai `start`-tól `end`-ig, mindkettőt beleértve, letöltés közben is.

        Letölteni csak azt tölti le, amit olvasnak, és új torrentet is csak olvasáskor vesz fel.
        """
        file = torrent.files[file_index]
        first_byte, last_byte = file.offset + start, file.offset + end
        first_piece, last_piece = first_byte // torrent.piece_size, last_byte // torrent.piece_size
        ahead = max(_READ_AHEAD_BYTES // torrent.piece_size, _MIN_READ_AHEAD_PIECES)
        loaded = await self._uninterrupted(self._open(torrent, first_piece, last_piece))
        reader = object()
        try:
            for piece in range(first_piece, last_piece + 1):
                self._move_window(loaded, reader, range(piece, min(piece + ahead, last_piece + 1)))
                data = await self._read_piece(torrent.info_hash, loaded, piece)
                piece_start = piece * torrent.piece_size
                view = memoryview(data)[max(first_byte - piece_start, 0) : last_byte - piece_start + 1]
                for offset in range(0, len(view), _CHUNK_BYTES):
                    yield bytes(view[offset : offset + _CHUNK_BYTES])
        finally:
            self._move_window(loaded, reader, None)

    async def _open(self, torrent: Torrent, first_piece: int, last_piece: int) -> _Loaded:
        info_hash = torrent.info_hash
        async with self._lock(info_hash):
            loaded = self._loaded.get(info_hash)
            if loaded is None:
                params = lt.add_torrent_params()
                params.ti = lt.torrent_info(torrent.data)
                handle = self._add(info_hash, params, wanted=first_piece)
                loaded = self._loaded[info_hash] = _Loaded(handle, playing=True, last_read=time.monotonic())
                # Rögtön mentjük: összeomlás után is seedelnünk kell, amit elkezdtünk letölteni.
                await self._store(info_hash, loaded)
            loaded.last_read = time.monotonic()
            if not loaded.playing:
                await self._session.wait_checked(info_hash)
                if (missing := self._first_missing(loaded, first_piece, last_piece)) is not None:
                    await self._readd(info_hash, loaded, wanted=missing)
            return loaded

    async def _read_piece(self, info_hash: str, loaded: _Loaded, piece: int) -> bytes:
        try:
            return await asyncio.wait_for(self._pieces.read(info_hash, piece), _RECONNECT_SECONDS)
        except TimeoutError:
            await self._uninterrupted(self._reconnect(info_hash, loaded, piece))
        try:
            return await asyncio.wait_for(self._pieces.read(info_hash, piece), _PIECE_SECONDS)
        except TimeoutError:
            raise Unavailable("Nem érkezik adat a torrenthálózatból.") from None

    async def _reconnect(self, info_hash: str, loaded: _Loaded, piece: int) -> None:
        """Ha senkihez sem kapcsolódunk, újra felveszi: a libtorrent magától nem mindig próbálkozik."""
        async with self._lock(info_hash):
            if loaded.handle is not None and not loaded.handle.status().num_peers:
                await self._readd(info_hash, loaded, wanted=piece)

    def _move_window(self, loaded: _Loaded, reader: object, window: range | None) -> None:
        loaded.last_read = time.monotonic()
        old = loaded.windows.pop(reader, range(0))
        if window is not None:
            loaded.windows[reader] = window
        handle = loaded.handle
        if handle is None:  # az újrafelvétel végén minden ablak érvénybe lép
            return
        for piece in old:
            if not any(piece in other for other in loaded.windows.values()) and not handle.have_piece(piece):
                # A határidő törlése a darabot letöltendőnek hagyná, ezért a prioritását is visszavesszük.
                handle.reset_piece_deadline(piece)
                handle.piece_priority(piece, _SKIP)
        if window is not None:
            self._want(handle, window, old)

    def _want(self, handle: "lt.torrent_handle", window: range, already: range = range(0)) -> None:
        for distance, piece in enumerate(window):
            if piece not in already and not handle.have_piece(piece):
                handle.piece_priority(piece, _WANT)
                handle.set_piece_deadline(piece, distance * _DEADLINE_STEP_MS)

    def _first_missing(self, loaded: _Loaded, first_piece: int, last_piece: int) -> int | None:
        assert loaded.handle is not None
        pieces = loaded.handle.status(lt.status_flags_t.query_pieces).pieces
        return next((piece for piece in range(first_piece, last_piece + 1) if not pieces[piece]), None)

    def _add(
        self, info_hash: str, params: "lt.add_torrent_params", wanted: int | None
    ) -> "lt.torrent_handle":
        """Felveszi a torrentet. `wanted`: az első hiányzó darab; nélküle csak seedel.

        Nézéshez már a felvételkor kell egy kért darab. Enélkül a libtorrent „csak feltöltőként”
        jelentkezik be, a seederek bontják a kapcsolatot, és később sem próbálkozik újra náluk.
        """
        assert params.ti is not None
        priorities = [_SKIP] * params.ti.num_pieces()
        if wanted is not None:
            priorities[wanted] = _WANT
        params.piece_priorities = priorities
        params.max_connections = _SEEDING_CONNECTIONS if wanted is None else _PLAYING_CONNECTIONS
        # Saját mappa: két azonos nevű torrent ne írhassa vagy törölhesse egymás fájljait.
        params.save_path = str((self._downloads_dir / info_hash).absolute())
        params.storage_mode = lt.storage_mode_t.storage_mode_sparse
        # Enélkül a libtorrent szüneteltetve venné fel, és maga döntené el, mikor indítja.
        params.flags &= ~(lt.torrent_flags.auto_managed | lt.torrent_flags.paused)
        handle = self._session.add(info_hash, params)
        self._pieces.attach(info_hash, handle)
        return handle

    async def _readd(self, info_hash: str, loaded: _Loaded, wanted: int | None) -> None:
        """Átvált nézés és seedelés között, a meglévő darabok és a számlálók megtartásával."""
        assert loaded.handle is not None
        data = await self._session.resume_data(loaded.handle)
        if data is None:
            raise Unavailable("A torrent állapota most nem menthető.")
        handle, loaded.handle = loaded.handle, None
        self._pieces.detach(info_hash)
        await self._session.remove(info_hash, handle)
        loaded.handle = self._add(info_hash, lt.read_resume_data(data), wanted)
        loaded.playing = wanted is not None
        await self._session.wait_checked(info_hash)
        self._pieces.attach(info_hash, loaded.handle)  # a közben kért darabok egy része már megvan
        for window in loaded.windows.values():
            self._want(loaded.handle, window)

    async def _maintain(self) -> None:
        while True:
            await asyncio.sleep(_MAINTENANCE_SECONDS)
            for info_hash in list(self._loaded):
                try:
                    await self._uninterrupted(self._rest(info_hash))
                    await self._save(info_hash, only_if_modified=True)
                except Exception as error:
                    logger.error("Sikertelen karbantartás: %s %s", info_hash, describe(error))

    async def _rest(self, info_hash: str) -> None:
        """Ha már nem nézik, elengedi a seedereket: két seeder között a kapcsolat csak a helyet foglalja."""
        async with self._lock(info_hash):
            loaded = self._loaded.get(info_hash)
            if loaded and loaded.playing and not loaded.in_use:
                await self._readd(info_hash, loaded, wanted=None)

    async def _save(self, info_hash: str, *, only_if_modified: bool = False) -> None:
        async with self._lock(info_hash):
            if loaded := self._loaded.get(info_hash):
                await self._store(info_hash, loaded, only_if_modified=only_if_modified)

    async def _store(self, info_hash: str, loaded: _Loaded, *, only_if_modified: bool = False) -> None:
        if loaded.handle is None:
            return
        data = await self._session.resume_data(loaded.handle, only_if_modified=only_if_modified)
        if data is not None:
            await asyncio.to_thread(self._resume.save, info_hash, data)

    def _lock(self, info_hash: str) -> asyncio.Lock:
        return self._locks.setdefault(info_hash, asyncio.Lock())

    async def _uninterrupted[T](self, work: Coroutine[object, object, T]) -> T:
        """Befejezi a munkát akkor is, ha a kérő lejátszó közben elmegy: félbehagyva elveszne a torrent."""
        task = asyncio.create_task(work)
        self._tasks.add(task)
        task.add_done_callback(self._tasks.discard)
        return await asyncio.shield(task)
