"""Darabok olvasása a libtorrentből. Az event loopon fut; a várakozók azonos darabra osztoznak."""

import asyncio

import libtorrent as lt

from stremhu.core.errors import Unavailable

# A frissen elkészült darab fájlja néha pár tizedmásodpercig még nem létezik: ENOENT, Windowson
# ERROR_FILE_NOT_FOUND vagy ERROR_PATH_NOT_FOUND.
_NOT_YET_ON_DISK = (2, 3)
_READ_ATTEMPTS = 4
_RETRY_SECONDS = 0.5

type PieceKey = tuple[str, int]


class PieceReader:
    def __init__(self) -> None:
        self._handles: dict[str, lt.torrent_handle] = {}
        self._waiting: dict[PieceKey, asyncio.Future[bytes]] = {}
        self._reading: dict[PieceKey, asyncio.Task[bytes]] = {}
        self._closed = False

    def attach(self, info_hash: str, handle: "lt.torrent_handle") -> None:
        """Innentől ebből a torrentből olvas. A korábban kért darabokat is ettől kéri újra."""
        self._handles[info_hash] = handle
        for key in self._waiting:
            if key[0] == info_hash:
                self._request(key)

    def detach(self, info_hash: str) -> None:
        self._handles.pop(info_hash, None)

    async def read(self, info_hash: str, piece: int) -> bytes:
        """A darab tartalma; ha még nincs letöltve, megvárja."""
        if self._closed:
            raise Unavailable("A szerver leáll.")
        key = (info_hash, piece)
        task = self._reading.get(key)
        if task is None:
            task = asyncio.create_task(self._read(key), name=f"piece-{piece}")
            self._reading[key] = task
            task.add_done_callback(lambda done: self._finished(key, done))
        # Egy lejátszó távozása nem szakíthatja meg azt, amire más is vár.
        return await asyncio.shield(task)

    async def _read(self, key: PieceKey) -> bytes:
        for attempt in range(1, _READ_ATTEMPTS + 1):
            # Előbb regisztrálunk, csak utána kérdezünk: így a közben elkészülő darab sem vész el.
            future = self._waiting[key] = asyncio.get_running_loop().create_future()
            self._request(key)
            try:
                return await future
            except FileNotFoundError:
                if attempt == _READ_ATTEMPTS:
                    raise Unavailable("A letöltött adat nem olvasható.") from None
                await asyncio.sleep(_RETRY_SECONDS)
            finally:
                self._waiting.pop(key, None)
        raise AssertionError("elérhetetlen")

    def _request(self, key: PieceKey) -> None:
        info_hash, piece = key
        handle = self._handles.get(info_hash)
        if handle is not None and handle.have_piece(piece):
            handle.read_piece(piece)

    def _finished(self, key: PieceKey, task: asyncio.Task[bytes]) -> None:
        self._reading.pop(key, None)
        if not task.cancelled():
            task.exception()  # ha minden várakozó elment, a hibát akkor is fel kell venni

    def on_downloaded(self, info_hash: str, piece: int) -> None:
        if (info_hash, piece) in self._waiting:
            self._request((info_hash, piece))

    def on_read(self, info_hash: str, piece: int, data: bytes, error: int) -> None:
        future = self._waiting.get((info_hash, piece))
        if future is None or future.done():
            return
        if not error:
            future.set_result(data)
        elif error in _NOT_YET_ON_DISK:
            future.set_exception(FileNotFoundError())
        else:
            future.set_exception(Unavailable("A letöltött adat nem olvasható."))

    async def close(self) -> None:
        self._closed = True
        tasks = list(self._reading.values())
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)
