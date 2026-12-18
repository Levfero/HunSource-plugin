import asyncio
import logging
import socket
from collections.abc import AsyncGenerator
from contextlib import suppress
from dataclasses import dataclass, field
from pathlib import Path

import libtorrent as lt

from stremhu.areas.engine._metadata import Torrent
from stremhu.areas.engine._pieces import PieceReader
from stremhu.areas.engine._settings import session_settings
from stremhu.core.log import describe

logger = logging.getLogger(__name__)

# Ennyi adatot kérünk előre a lejátszás mögé, határidővel.
_READ_AHEAD_BYTES = 32 * 1024 * 1024
_MIN_READ_AHEAD_PIECES = 4
_DEADLINE_STEP_MS = 300
_CHUNK_BYTES = 1024 * 1024
_GOODBYE_SECONDS = 3
_SKIP, _WANT = 0, 1  # a libtorrent darabprioritásai


@dataclass(slots=True)
class _Loaded:
    handle: "lt.torrent_handle"
    # Futó olvasásonként az előre kért darabok; ami egyikben sincs benne, az nem töltődik.
    windows: dict[object, range] = field(default_factory=dict)


class Engine:
    """Egy libtorrent-munkamenet. A `start` és a `close` között használható, egyetlen event loopon."""

    def __init__(self, downloads_dir: Path, listen: str) -> None:
        self._downloads_dir = downloads_dir
        self._listen = listen
        self._loaded: dict[str, _Loaded] = {}
        self._pieces = PieceReader()
        self._running: set[str] = set()  # nem szüneteltetett torrentek
        self._announcing: set[str] = set()  # ezek most várnak a tracker válaszára
        self._quiet = asyncio.Event()  # egyik halmazban sincs semmi

    async def start(self) -> None:
        await asyncio.to_thread(self._downloads_dir.mkdir, parents=True, exist_ok=True)
        self._session = lt.session(session_settings(self._listen))
        # A libtorrent egy bájttal jelzi, hogy van feldolgozandó esemény. Python-függvényt nem
        # adhatunk át neki, mert azt a saját szálán, a GIL-re várva hívná.
        self._wakeup, self._signal = socket.socketpair()
        self._wakeup.setblocking(False)
        self._signal.setblocking(False)
        self._session.set_alert_fd(self._signal.fileno())
        self._alerts = asyncio.create_task(self._pump_alerts(), name="torrent-alerts")

    async def close(self) -> None:
        await self._pieces.close()
        await self._say_goodbye()
        self._alerts.cancel()
        await asyncio.gather(self._alerts, return_exceptions=True)
        self._loaded.clear()
        del self._session
        self._wakeup.close()
        self._signal.close()

    async def _say_goodbye(self) -> None:
        """Kijelentkezik a trackerekről, és megvárja a válaszukat.

        A munkamenet bontása is megtenné, de az a várakozás alatt a GIL-t is fogja, vagyis az egész
        program megállna.
        """
        self._quiet.clear()
        self._session.pause()
        if self._running:
            with suppress(TimeoutError):
                await asyncio.wait_for(self._quiet.wait(), _GOODBYE_SECONDS)

    def _load(self, torrent: Torrent, first_piece: int) -> _Loaded:
        """Az első kért darabbal együtt veszi fel a torrentet, ha még nincs bent.

        Kért darab nélkül a libtorrent „csak feltöltőként” jelentkezne be a trackerre és a peerekhez.
        A seederek erre bontják a kapcsolatot, és a következő olvasás sokáig nem kapna adatot.
        """
        if loaded := self._loaded.get(torrent.info_hash):
            return loaded
        params = lt.add_torrent_params()
        params.ti = lt.torrent_info(torrent.data)
        params.save_path = str(self._downloads_dir.absolute())
        params.storage_mode = lt.storage_mode_t.storage_mode_sparse
        priorities = [_SKIP] * params.ti.num_pieces()
        priorities[first_piece] = _WANT
        params.piece_priorities = priorities
        # Enélkül a libtorrent szüneteltetve venné fel, és maga döntené el, mikor indítja.
        params.flags &= ~(lt.torrent_flags.auto_managed | lt.torrent_flags.paused)
        loaded = self._loaded[torrent.info_hash] = _Loaded(self._session.add_torrent(params))
        self._running.add(torrent.info_hash)
        return loaded

    async def read(self, torrent: Torrent, file_index: int, start: int, end: int) -> AsyncGenerator[bytes]:
        """A fájl bájtjai `start`-tól `end`-ig, mindkettőt beleértve, letöltés közben is.

        Letölteni csak azt tölti le, amit olvasnak, és a hálózathoz is csak olvasáskor nyúl.
        """
        file = torrent.files[file_index]
        first_byte, last_byte = file.offset + start, file.offset + end
        first_piece, last_piece = first_byte // torrent.piece_size, last_byte // torrent.piece_size
        loaded = self._load(torrent, first_piece)
        ahead = max(_READ_AHEAD_BYTES // torrent.piece_size, _MIN_READ_AHEAD_PIECES)
        reader = object()
        try:
            for piece in range(first_piece, last_piece + 1):
                self._move_window(loaded, reader, range(piece, min(piece + ahead, last_piece + 1)))
                data = await self._pieces.read(loaded.handle, torrent.info_hash, piece)
                piece_start = piece * torrent.piece_size
                view = memoryview(data)[max(first_byte - piece_start, 0) : last_byte - piece_start + 1]
                for offset in range(0, len(view), _CHUNK_BYTES):
                    yield bytes(view[offset : offset + _CHUNK_BYTES])
        finally:
            self._move_window(loaded, reader, None)

    def _move_window(self, loaded: _Loaded, reader: object, window: range | None) -> None:
        old = loaded.windows.pop(reader, range(0))
        if window is not None:
            loaded.windows[reader] = window
        handle = loaded.handle
        if not handle.is_valid():
            return
        for piece in old:
            if not any(piece in other for other in loaded.windows.values()) and not handle.have_piece(piece):
                # A határidő törlése a darabot letöltendőnek hagyná, ezért a prioritását is visszavesszük.
                handle.reset_piece_deadline(piece)
                handle.piece_priority(piece, _SKIP)
        for distance, piece in enumerate(window or ()):
            if piece not in old and not handle.have_piece(piece):
                handle.piece_priority(piece, _WANT)
                handle.set_piece_deadline(piece, distance * _DEADLINE_STEP_MS)

    async def _pump_alerts(self) -> None:
        loop = asyncio.get_running_loop()
        while True:
            # A `pop_alerts` a korábban kapott eseményeket felszabadítja: ami kell belőlük, azt
            # még a következő hívás előtt Python-adattá kell alakítani.
            for alert in self._session.pop_alerts():
                try:
                    self._handle(alert)
                except Exception as error:
                    logger.error("Hibás torrentesemény: %s %s", type(alert).__name__, describe(error))
            if not self._running and not self._announcing:
                self._quiet.set()
            await loop.sock_recv(self._wakeup, 4096)

    def _handle(self, alert: "lt.alert") -> None:
        match alert:
            case lt.piece_finished_alert():
                self._pieces.on_downloaded(alert.handle, str(alert.handle.info_hash()), alert.piece_index)
            case lt.read_piece_alert():
                error = alert.error.value()
                data = b"" if error else bytes(alert.buffer)
                self._pieces.on_read(str(alert.handle.info_hash()), alert.piece, data, error)
            case lt.tracker_announce_alert():
                self._announcing.add(str(alert.handle.info_hash()))
            case lt.tracker_reply_alert() | lt.tracker_error_alert():
                self._announcing.discard(str(alert.handle.info_hash()))
            case lt.torrent_paused_alert():
                self._running.discard(str(alert.handle.info_hash()))
            case lt.torrent_error_alert():
                logger.error("Torrenthiba: %s", alert.error.message())
