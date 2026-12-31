import asyncio
import logging
import shutil
import tempfile
import time
from collections.abc import AsyncGenerator, Coroutine, Mapping
from contextlib import suppress
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Literal
from urllib.parse import urlsplit
from weakref import WeakValueDictionary

import libtorrent as lt

from hunsource.areas.engine._metadata import Torrent
from hunsource.areas.engine._pieces import PieceReader
from hunsource.areas.engine._resume import ResumeFiles
from hunsource.areas.engine._session import TorrentSession
from hunsource.areas.engine._settings import Connection, Direct, Limits, Network
from hunsource.core.errors import InvalidRequest, Unavailable
from hunsource.core.log import describe
from hunsource.core.tasks import Background, cancel
from hunsource.core.texts import Text

logger = logging.getLogger(__name__)

# How much data to request ahead of playback, with deadlines.
_READ_AHEAD_BYTES = 32 * 1024 * 1024
_MIN_READ_AHEAD_PIECES = 4
_DEADLINE_STEP_MS = 300
_CHUNK_BYTES = 1024 * 1024
_SKIP, _WANT = 0, 1  # libtorrent piece priorities

# How long to stay connected to seeders after the last read: seeking, pausing, next episode.
_KEEP_PEERS_SECONDS = 60
_MAINTENANCE_SECONDS = 60
# How long to wait for a piece: patiently, then with quick retries, then over uTP too.
_PATIENT_SECONDS, _RECONNECT_SECONDS, _PIECE_SECONDS = 1, 9, 120
_PLAYING_CONNECTIONS, _SEEDING_CONNECTIONS = 150, 20


@dataclass(frozen=True, slots=True)
class StoredTorrent:
    """A torrent in the engine, as seen from outside."""

    info_hash: str
    name: str
    size: int  # how much of it is on disk
    full_size: int
    is_whole: bool  # everything is downloaded, not only what is watched
    in_use: bool
    idle_seconds: float  # since it was last read; 0 while somebody is reading it
    peers: int
    uploaded: int  # since it was added
    download_rate: int  # bytes per second
    upload_rate: int


@dataclass(frozen=True, slots=True)
class StoredFile:
    path: str
    size: int
    done: int  # how much of it is on disk


@dataclass(frozen=True, slots=True)
class Announcing:
    """How the tracker answers. Its address is left out, because it contains the user's key."""

    host: str
    state: Literal["works", "fails", "waits"]
    message: str


@dataclass(frozen=True, slots=True)
class TorrentDetails:
    files: tuple[StoredFile, ...]
    piece_size: int
    pieces: int
    pieces_done: int
    downloaded: int  # since it was added, like the next one
    uploaded: int
    added_at: datetime
    seeding_seconds: int  # with everything that was asked for on the disk
    connected_seeders: int
    connected_downloaders: int
    all_seeders: int | None  # according to the tracker, if it has told
    all_downloaders: int | None
    next_announce_seconds: int
    trackers: tuple[Announcing, ...]


@dataclass(slots=True)
class _Loaded:
    """Only `_readd` switches between the two states: `playing` while downloading, otherwise it only seeds."""

    handle: "lt.torrent_handle | None"  # none while being re-added
    playing: bool
    whole: bool  # everything has to be downloaded, not only what is watched
    last_read: float
    # The pieces requested ahead by each running read; a piece in none of them is not downloaded.
    windows: dict[object, range] = field(default_factory=dict)

    @property
    def in_use(self) -> bool:
        return bool(self.windows) or self.idle_seconds < _KEEP_PEERS_SECONDS

    @property
    def idle_seconds(self) -> float:
        return 0 if self.windows else time.monotonic() - self.last_read


class Engine:
    """Downloads what is watched and seeds what was downloaded. Usable between `start` and `close`."""

    def __init__(self, data_dir: Path, listen: str) -> None:
        self._data_dir = data_dir
        self._downloads_dir = data_dir / "downloads"
        self._resume = ResumeFiles(data_dir / "torrents")
        self._pieces = PieceReader()
        self._session = TorrentSession(listen, self._pieces)
        self._loaded: dict[str, _Loaded] = {}
        # Adding, saving and removing the same torrent must not overlap.
        self._locks: WeakValueDictionary[str, asyncio.Lock] = WeakValueDictionary()
        self._background = Background()

    async def start(self, network: Network = Direct(), connection: Connection = Connection()) -> None:
        await self._session.start(network, connection)
        self.use_limits(Limits())
        for info_hash, data in await asyncio.to_thread(lambda: list(self._resume.load_all())):
            try:
                loaded = self._restore(info_hash, lt.read_resume_data(data))
            except Exception as error:
                logger.error("Nem folytatható torrent: %s %s", info_hash, describe(error))
                continue
            self._loaded[info_hash] = loaded
        logger.info("Folytatott torrentek: %d", len(self._loaded))
        if problem := await self.storage_problem():
            logger.error("%s Mappa: %s", problem, self._downloads_dir)
        self._maintenance = asyncio.create_task(self._maintain(), name="torrent-maintenance")

    def _restore(self, info_hash: str, params: "lt.add_torrent_params") -> _Loaded:
        # The saved priorities tell what was asked for: libtorrent leaves them out if everything is wanted.
        whole = all(params.piece_priorities)
        complete = all(params.have_pieces) and len(params.have_pieces) > 0
        playing = whole and not complete
        handle = self._add(info_hash, params, wanted=None, whole=whole, playing=playing)
        return _Loaded(handle, playing, whole, last_read=float("-inf"))

    def adopt(self, torrent: Torrent, state: bytes | None, folder: Path, *, whole: bool) -> None:
        """Takes over a torrent from another program that uses libtorrent. Call it before `start`.

        `state` is the resume data of that program. Its files are linked, so they stay in `folder` too.
        """
        original = lt.load_torrent_buffer(torrent.data)
        assert original.ti is not None
        params = lt.read_resume_data(state) if state else original
        params.ti = original.ti
        # Otherwise it would have the trackers of the saved state, which may be none.
        params.trackers, params.tracker_tiers = original.trackers, original.tracker_tiers
        params.piece_priorities = [] if whole else [_SKIP] * original.ti.num_pieces()
        for file in torrent.files:
            source, target = folder / file.path, self._downloads_dir / torrent.info_hash / file.path
            if source.is_file() and not target.exists():
                target.parent.mkdir(parents=True, exist_ok=True)
                try:
                    target.hardlink_to(source)
                except OSError:
                    raise InvalidRequest("A letöltött fájlok nem ugyanazon a köteten vannak.") from None
        self._resume.save(torrent.info_hash, bytes(lt.write_resume_data_buf(params)))

    async def close(self) -> None:
        self._maintenance.cancel()
        self._session.stop_waiting()
        await self._pieces.close()
        await cancel(self._maintenance)
        await self._background.finish()
        await asyncio.gather(*(self._save(info_hash) for info_hash in list(self._loaded)))
        await self._session.close()
        self._loaded.clear()

    def use_limits(self, limits: Limits) -> None:
        self._session.use_limits(limits)

    def use_connection(self, connection: Connection) -> None:
        """Running connections stay as they are, the new ones follow it."""
        self._session.use_connection(connection)

    async def use_network(self, network: Network) -> None:
        """Leads all the traffic another way from now on; running downloads continue there."""
        await self._session.use_network(network)
        for loaded in self._loaded.values():
            if not loaded.windows and not loaded.whole:
                # It has just announced itself without a wanted piece, see `_add`. The next read re-adds it.
                loaded.playing = False

    def announce(self) -> None:
        """Call it when the network works again after an interruption."""
        for loaded in self._loaded.values():
            if loaded.handle is not None:
                self._session.announce(loaded.handle)

    def torrents(self) -> list[StoredTorrent]:
        found: list[StoredTorrent] = []
        for info_hash, loaded in self._loaded.items():
            if loaded.handle is not None:
                status = loaded.handle.status()
                found.append(
                    StoredTorrent(
                        info_hash=info_hash,
                        name=status.name,
                        size=status.total_done,
                        full_size=status.total,
                        is_whole=loaded.whole,
                        in_use=loaded.in_use,
                        idle_seconds=loaded.idle_seconds,
                        peers=status.num_peers,
                        uploaded=status.all_time_upload,
                        download_rate=status.download_payload_rate,
                        upload_rate=status.upload_payload_rate,
                    )
                )
        return found

    def details(self, info_hash: str) -> TorrentDetails | None:
        if (handle := self._handle(info_hash)) is None:
            return None
        status, info = handle.status(), handle.torrent_file()
        if info is None:
            return None
        layout = info.layout()
        done = handle.file_progress(lt.file_progress_flags_t.piece_granularity)
        return TorrentDetails(
            files=tuple(
                StoredFile(layout.file_path(index).replace("\\", "/"), layout.file_size(index), done[index])
                for index in range(layout.num_files())
            ),
            piece_size=info.piece_length(),
            pieces=info.num_pieces(),
            pieces_done=status.num_pieces,
            downloaded=status.all_time_download,
            uploaded=status.all_time_upload,
            added_at=datetime.fromtimestamp(status.added_time, UTC),
            seeding_seconds=int(status.finished_duration.total_seconds()),
            connected_seeders=status.num_seeds,
            connected_downloaders=status.num_peers - status.num_seeds,
            all_seeders=status.num_complete if status.num_complete >= 0 else None,
            all_downloaders=status.num_incomplete if status.num_incomplete >= 0 else None,
            next_announce_seconds=max(int(status.next_announce.total_seconds()), 0),
            trackers=tuple(_announcing(tracker) for tracker in handle.trackers()),
        )

    def has_torrent(self, info_hash: str) -> bool:
        """Whether this torrent is on the disk."""
        return self._handle(info_hash) is not None

    def file_done(self, info_hash: str, file_index: int) -> int:
        """How many bytes of this file are on the disk."""
        if (handle := self._handle(info_hash)) is None:
            return 0
        progress = handle.file_progress(lt.file_progress_flags_t.piece_granularity)
        return progress[file_index] if 0 <= file_index < len(progress) else 0

    def has_file(self, info_hash: str, file_index: int, size: int) -> bool:
        """Whether the whole file is on the disk."""
        return self.file_done(info_hash, file_index) >= size

    def has_rest(self, torrent: Torrent, file_index: int, start: int) -> bool:
        """Whether the file is on the disk from this byte to its end."""
        if (handle := self._handle(torrent.info_hash)) is None:
            return False
        file = torrent.files[file_index]
        first, last = file.offset + min(start, file.size - 1), file.offset + file.size - 1
        return _first_missing(handle, first // torrent.piece_size, last // torrent.piece_size) is None

    def _handle(self, info_hash: str) -> "lt.torrent_handle | None":
        """None if there is no such torrent, or it is just being re-added."""
        loaded = self._loaded.get(info_hash)
        return loaded.handle if loaded else None

    def free_space(self) -> int:
        """For the downloads, which may be on a disk of their own."""
        has_downloads = self._downloads_dir.is_dir()
        return shutil.disk_usage(self._downloads_dir if has_downloads else self._data_dir).free

    async def storage_problem(self) -> Text | None:
        """Why nothing can be downloaded; libtorrent would only try again and again, without a word."""
        try:
            await asyncio.to_thread(self._try_writing)
        except PermissionError:
            return Text("A szerver nem írhat a letöltések mappájába, ezért új letöltés nem indul el.")
        except OSError:
            return Text("A letöltések lemeze megtelt vagy nem érhető el, ezért új letöltés nem indul el.")
        return None

    def _try_writing(self) -> None:
        self._downloads_dir.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryFile(dir=self._downloads_dir) as file:
            file.write(b"x")

    async def remove(self, info_hash: str) -> bool:
        """Deletes the torrent together with its data. Never touches one that is being watched."""
        return await self._uninterrupted(self._remove(info_hash))

    async def _remove(self, info_hash: str) -> bool:
        async with self._lock(info_hash):
            loaded = self._loaded.get(info_hash)
            if loaded is None or loaded.handle is None or loaded.in_use:
                return False
            del self._loaded[info_hash]
            self._pieces.detach(info_hash)
            # The state file goes first: the torrent must not come back after an interrupted removal.
            await asyncio.to_thread(self._resume.delete, info_hash)
            await self._session.remove(info_hash, loaded.handle, delete_files=True)
            await asyncio.to_thread(shutil.rmtree, self._downloads_dir / info_hash, ignore_errors=True)
            return True

    async def use_whole(self, info_hash: str, wanted: bool) -> bool:
        """Starts or stops downloading everything. What is on the disk stays. `False`: no such torrent."""
        return await self._uninterrupted(self._use_whole(info_hash, wanted))

    async def _use_whole(self, info_hash: str, wanted: bool) -> bool:
        async with self._lock(info_hash):
            loaded = self._loaded.get(info_hash)
            if loaded is None or loaded.handle is None:
                return False
            if loaded.whole == wanted:
                return True
            await self._session.wait_checked(info_hash)
            if wanted:
                await self._want_whole(info_hash, loaded)
            elif loaded.windows:  # somebody is watching it, so only the rest is given up
                loaded.whole = False
                ahead = {piece for window in loaded.windows.values() for piece in window}
                for piece, is_here in enumerate(_pieces(loaded.handle)):
                    if not is_here and piece not in ahead:
                        loaded.handle.piece_priority(piece, _SKIP)
            else:
                loaded.whole = False
                await self._readd(info_hash, loaded, wanted=None)
            await self._store(info_hash, loaded)
            return True

    async def _want_whole(self, info_hash: str, loaded: _Loaded) -> None:
        loaded.whole = True
        assert loaded.handle is not None
        if (missing := _first_missing(loaded.handle, 0)) is not None:
            await self._readd(info_hash, loaded, wanted=missing)

    async def read(
        self, torrent: Torrent, file_index: int, start: int, end: int, *, whole: bool = False
    ) -> AsyncGenerator[bytes]:
        """The file's bytes from `start` to `end`, both included, even while downloading.

        Adds a new torrent only when it is read. Downloads only what is read, unless `whole` asks for the
        entire torrent.
        """
        file = torrent.files[file_index]
        first_byte, last_byte = file.offset + start, file.offset + end
        first_piece, last_piece = first_byte // torrent.piece_size, last_byte // torrent.piece_size
        ahead = max(_READ_AHEAD_BYTES // torrent.piece_size, _MIN_READ_AHEAD_PIECES)
        loaded = await self._uninterrupted(self._open(torrent, first_piece, last_piece, whole=whole))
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

    async def _open(self, torrent: Torrent, first_piece: int, last_piece: int, *, whole: bool) -> _Loaded:
        info_hash = torrent.info_hash
        async with self._lock(info_hash):
            loaded = self._loaded.get(info_hash)
            if loaded is None:
                params = lt.add_torrent_params()
                params.ti = lt.torrent_info(torrent.data)
                handle = self._add(info_hash, params, wanted=first_piece, whole=whole, playing=True)
                loaded = _Loaded(handle, playing=True, whole=whole, last_read=time.monotonic())
                self._loaded[info_hash] = loaded
                # Save at once: after a crash we still have to seed what we started to download.
                await self._store(info_hash, loaded)
            loaded.last_read = time.monotonic()
            if whole and not loaded.whole:  # the setting of the tracker has changed since it was added
                await self._session.wait_checked(info_hash)
                await self._want_whole(info_hash, loaded)
            if not loaded.playing:
                await self._session.wait_checked(info_hash)
                assert loaded.handle is not None
                if (missing := _first_missing(loaded.handle, first_piece, last_piece)) is not None:
                    await self._readd(info_hash, loaded, wanted=missing)
            return loaded

    async def _read_piece(self, info_hash: str, loaded: _Loaded, piece: int) -> bytes:
        with suppress(TimeoutError):
            return await asyncio.wait_for(self._pieces.read(info_hash, piece), _PATIENT_SECONDS)
        self._session.hurry(True)
        try:
            return await asyncio.wait_for(self._pieces.read(info_hash, piece), _RECONNECT_SECONDS)
        except TimeoutError:
            self._session.call_over_utp(True)
        finally:
            self._session.hurry(False)
        try:
            await self._uninterrupted(self._reconnect(info_hash, loaded, piece))
            return await asyncio.wait_for(self._pieces.read(info_hash, piece), _PIECE_SECONDS)
        except TimeoutError:
            raise Unavailable("Nem érkezik adat a torrenthálózatból.") from None
        finally:
            self._session.call_over_utp(False)

    async def _reconnect(self, info_hash: str, loaded: _Loaded, piece: int) -> None:
        """Re-adds the torrent if it has no connections: libtorrent does not always retry on its own."""
        async with self._lock(info_hash):
            if loaded.handle is not None and not loaded.handle.status().num_peers:
                await self._readd(info_hash, loaded, wanted=piece)

    def _move_window(self, loaded: _Loaded, reader: object, window: range | None) -> None:
        loaded.last_read = time.monotonic()
        old = loaded.windows.pop(reader, range(0))
        if window is not None:
            loaded.windows[reader] = window
        handle = loaded.handle
        if handle is None:  # every window takes effect once re-adding is done
            return
        for piece in old:
            if not any(piece in other for other in loaded.windows.values()) and not handle.have_piece(piece):
                handle.reset_piece_deadline(piece)
                if not loaded.whole:  # clearing the deadline alone would leave the piece wanted
                    handle.piece_priority(piece, _SKIP)
        if window is not None:
            self._want(handle, window, old)

    def _want(self, handle: "lt.torrent_handle", window: range, already: range = range(0)) -> None:
        for distance, piece in enumerate(window):
            if piece not in already and not handle.have_piece(piece):
                handle.piece_priority(piece, _WANT)
                handle.set_piece_deadline(piece, distance * _DEADLINE_STEP_MS)

    def _add(
        self,
        info_hash: str,
        params: "lt.add_torrent_params",
        *,
        wanted: int | None,
        whole: bool,
        playing: bool,
    ) -> "lt.torrent_handle":
        """Adds the torrent. `wanted` is the first missing piece that is going to be read.

        For watching, a piece must already be wanted when the torrent is added. Otherwise libtorrent
        introduces itself as upload-only, seeders disconnect, and it does not try them again later.
        """
        assert params.ti is not None
        priorities = [_WANT if whole else _SKIP] * params.ti.num_pieces()
        if wanted is not None:
            priorities[wanted] = _WANT
        params.piece_priorities = priorities
        params.max_connections = _PLAYING_CONNECTIONS if playing else _SEEDING_CONNECTIONS
        # Separate folders: two torrents with the same name must not write or delete each other's files.
        params.save_path = str((self._downloads_dir / info_hash).absolute())
        params.storage_mode = lt.storage_mode_t.storage_mode_sparse
        # Otherwise libtorrent would add it paused and decide by itself when to start it.
        params.flags &= ~(lt.torrent_flags.auto_managed | lt.torrent_flags.paused)
        handle = self._session.add(info_hash, params)
        self._pieces.attach(info_hash, handle)
        return handle

    async def _readd(self, info_hash: str, loaded: _Loaded, wanted: int | None) -> None:
        """Switches between watching and seeding, keeping the existing pieces and the counters."""
        assert loaded.handle is not None
        data = await self._session.resume_data(loaded.handle)
        if data is None:
            raise Unavailable("A torrent állapota most nem menthető.")
        handle, loaded.handle = loaded.handle, None
        self._pieces.detach(info_hash)
        await self._session.remove(info_hash, handle)
        loaded.playing = wanted is not None
        loaded.handle = self._add(
            info_hash, lt.read_resume_data(data), wanted=wanted, whole=loaded.whole, playing=loaded.playing
        )
        await self._session.wait_checked(info_hash)
        self._pieces.attach(info_hash, loaded.handle)  # some requested pieces may be here already
        for window in loaded.windows.values():
            self._want(loaded.handle, window)

    async def _maintain(self) -> None:
        while True:
            await asyncio.sleep(_MAINTENANCE_SECONDS)
            for info_hash in list(self._loaded):
                try:
                    await self._uninterrupted(self._rest(info_hash))
                    await self._uninterrupted(self._save(info_hash, only_if_modified=True))
                except Exception as error:
                    logger.error("Sikertelen karbantartás: %s %s", info_hash, describe(error))

    async def _rest(self, info_hash: str) -> None:
        """Lets the seeders go once nobody is watching: seeder-to-seeder connections only take up slots."""
        async with self._lock(info_hash):
            loaded = self._loaded.get(info_hash)
            if loaded is None or loaded.handle is None or not loaded.playing or loaded.in_use:
                return
            if loaded.whole and not loaded.handle.status().is_seeding:
                return  # still downloading the rest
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
        """Finishes the work even if the player leaves meanwhile: the torrent would be lost halfway."""
        return await asyncio.shield(self._background.start(work))


def _pieces(handle: "lt.torrent_handle") -> list[bool]:
    return handle.status(lt.status_flags_t.query_pieces).pieces


def _first_missing(handle: "lt.torrent_handle", first: int, last: int | None = None) -> int | None:
    """Of the pieces from `first` to `last`, both included; without `last`, to the end of the torrent."""
    pieces = _pieces(handle)
    end = len(pieces) if last is None else last + 1
    return next((piece for piece in range(first, end) if not pieces[piece]), None)


def _announcing(tracker: Mapping[str, Any]) -> Announcing:
    """libtorrent calls the tracker from every address of the machine; one success is enough."""
    tries = [attempt for endpoint in tracker["endpoints"] for attempt in endpoint["info_hashes"]]
    works = any(attempt["start_sent"] and not attempt["fails"] for attempt in tries)
    fails = any(attempt["fails"] for attempt in tries)
    message = next((attempt["message"] for attempt in tries if attempt["message"]), "")
    state = "works" if works else "fails" if fails else "waits"
    return Announcing(urlsplit(tracker["url"]).hostname or "?", state, message)
