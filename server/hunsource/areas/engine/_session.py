"""The libtorrent session: matches requests with the events that answer them."""

import asyncio
import logging
import socket
from collections.abc import Callable
from contextlib import suppress

import libtorrent as lt

from hunsource.areas.engine._pieces import PieceReader
from hunsource.areas.engine._settings import (
    RETRY_SECONDS,
    Connection,
    Limits,
    Network,
    limit_settings,
    network_settings,
    session_settings,
)
from hunsource.core.log import describe
from hunsource.core.tasks import cancel

logger = logging.getLogger(__name__)

_GOODBYE_SECONDS = 3
_ANSWER_SECONDS = 5
_DELETE_SECONDS = 60  # deleting many large files on a slow disk

_CHECKING = (lt.torrent_status.states.checking_files, lt.torrent_status.states.checking_resume_data)

type _Question = tuple[str, str]  # what we are waiting for, and for which torrent


class TorrentSession:
    """Usable between `start` and `close`, on a single event loop."""

    def __init__(self, listen: str, pieces: PieceReader) -> None:
        self._listen = listen
        self._pieces = pieces
        self._answers: dict[_Question, asyncio.Future[bytes | None]] = {}
        self._errors: dict[str, str] = {}  # the last one of each torrent
        self._checked: dict[str, asyncio.Event] = {}
        self._stopping = False
        self._running: set[str] = set()  # torrents that are not paused
        self._signing_off: set[str] = set()  # the tracker has not confirmed yet that they signed off
        self._quiet = asyncio.Event()  # both sets are empty

    async def start(self, network: Network, connection: Connection) -> None:
        self._network, self._connection = network, connection
        self._session = lt.session(session_settings(self._listen, network, connection))
        # libtorrent writes one byte when there are events to process. It cannot be given a Python
        # function, because it would call that on its own thread, waiting for the GIL.
        self._wakeup, self._signal = socket.socketpair()
        self._wakeup.setblocking(False)
        self._signal.setblocking(False)
        self._session.set_alert_fd(self._signal.fileno())
        self._alerts = asyncio.create_task(self._pump_alerts(), name="torrent-alerts")

    def use_limits(self, limits: Limits) -> None:
        self._session.apply_settings(limit_settings(limits))

    async def use_network(self, network: Network) -> None:
        """Switches every torrent over. Nothing of the old connections remains."""
        await self._say_goodbye()
        self._network = network
        self._session.apply_settings(network_settings(self._listen, network, self._connection))
        self._session.resume()

    def use_connection(self, connection: Connection) -> None:
        self._connection = connection
        self._session.apply_settings(network_settings(self._listen, self._network, connection))

    def call_over_utp(self, wanted: bool) -> None:
        """For when TCP brings no data. It stays off if uTP is not allowed at all (e.g. through the VPN)."""
        is_on = wanted and self._session.get_settings().get("enable_incoming_utp", False)
        self._session.apply_settings({"enable_outgoing_utp": is_on})

    def hurry(self, wanted: bool) -> None:
        """Peers that turned us away are called again every second. Those that insist on encryption only
        accept the second call. The rest are called in vain, so this is only for while a viewer waits."""
        self._session.apply_settings({"min_reconnect_time": 1 if wanted else RETRY_SECONDS})

    def announce(self, handle: "lt.torrent_handle") -> None:
        """Calls the trackers now; after a failure libtorrent would wait longer and longer."""
        handle.force_reannounce(0, -1, lt.reannounce_flags_t.ignore_min_interval)

    def stop_waiting(self) -> None:
        """Call before `close`: checking a large torrent can take minutes, and shutdown must not wait."""
        self._stopping = True
        for info_hash, checked in self._checked.items():
            if not checked.is_set():
                self._running.discard(info_hash)  # it has not announced itself anywhere yet
                checked.set()

    async def close(self) -> None:
        await self._say_goodbye()
        await cancel(self._alerts)
        del self._session
        self._wakeup.close()
        self._signal.close()

    async def _say_goodbye(self) -> None:
        """Signs off from the trackers and waits for their responses.

        Destroying the session would do this too, but it holds the GIL while waiting, which would
        freeze the whole program.
        """
        self._quiet.clear()
        self._session.pause()
        if self._running:
            with suppress(TimeoutError):
                await asyncio.wait_for(self._quiet.wait(), _GOODBYE_SECONDS)

    def add(self, info_hash: str, params: "lt.add_torrent_params") -> "lt.torrent_handle":
        self._checked[info_hash] = asyncio.Event()
        handle = self._session.add_torrent(params)
        self._running.add(info_hash)
        return handle

    async def wait_checked(self, info_hash: str) -> None:
        """Waits until it is known which pieces are on disk."""
        if not self._stopping:
            await self._checked[info_hash].wait()

    async def resume_data(
        self, handle: "lt.torrent_handle", *, only_if_modified: bool = False
    ) -> bytes | None:
        """The torrent's state to save; `None` if it has not changed or could not be produced."""
        kinds = lt.save_resume_flags_t
        flags = kinds.flush_disk_cache | kinds.save_info_dict
        if only_if_modified:
            flags |= kinds.only_if_modified
        return await self._ask("resume", handle, _ANSWER_SECONDS, lambda: handle.save_resume_data(flags))

    async def remove(
        self, info_hash: str, handle: "lt.torrent_handle", *, delete_files: bool = False
    ) -> None:
        kind, seconds = ("deleted", _DELETE_SECONDS) if delete_files else ("removed", _ANSWER_SECONDS)
        options = lt.options_t.delete_files if delete_files else 0
        await self._ask(kind, handle, seconds, lambda: self._session.remove_torrent(handle, options))
        self._checked.pop(info_hash, None)
        self._errors.pop(info_hash, None)

    async def _ask(
        self, kind: str, handle: "lt.torrent_handle", seconds: float, request: Callable[[], object]
    ) -> bytes | None:
        question = (kind, str(handle.info_hash()))
        future = self._answers[question] = asyncio.get_running_loop().create_future()
        try:
            request()
            return await asyncio.wait_for(future, seconds)
        except TimeoutError:
            logger.warning("A torrentmotor nem válaszolt időben: %s", kind)
            return None
        finally:
            del self._answers[question]

    def _answer(self, kind: str, info_hash: str, value: bytes | None = None) -> None:
        future = self._answers.get((kind, info_hash))
        if future is not None and not future.done():
            future.set_result(value)

    async def _pump_alerts(self) -> None:
        loop = asyncio.get_running_loop()
        while True:
            # `pop_alerts` frees the events returned earlier: whatever is needed from them must be turned
            # into Python data before the next call.
            for alert in self._session.pop_alerts():
                try:
                    self._handle(alert)
                except Exception as error:
                    logger.error("Hibás torrentesemény: %s %s", type(alert).__name__, describe(error))
            if not self._running and not self._signing_off:
                self._quiet.set()
            await loop.sock_recv(self._wakeup, 4096)

    def _handle(self, alert: "lt.alert") -> None:
        match alert:
            # For a removed torrent `handle` is already empty; only the event still has the identifier.
            case lt.torrent_removed_alert():
                info_hash = str(alert.info_hash)
                self._running.discard(info_hash)
                self._signing_off.discard(info_hash)
                self._answer("removed", info_hash)
            case lt.torrent_deleted_alert() | lt.torrent_delete_failed_alert():
                self._answer("deleted", str(alert.info_hash))
            case lt.alerts_dropped_alert():
                logger.warning("Elveszett torrentesemények: a szerver nem győzte feldolgozni őket.")
                self._look_for_checked()
            case lt.listen_failed_alert():
                logger.warning("A torrentport nem nyitható meg, kevesebb peer ér el: %s", alert.message())
            case lt.torrent_alert():
                self._handle_torrent(alert, str(alert.handle.info_hash()))

    def _look_for_checked(self) -> None:
        """For when the event may have been lost: whoever waits for it would wait forever."""
        for handle in self._session.get_torrents():
            checked = self._checked.get(str(handle.info_hash()))
            if checked and not checked.is_set() and handle.status().state not in _CHECKING:
                checked.set()

    def _note_error(self, info_hash: str, message: str) -> None:
        """Once is enough: the same error may come hundreds of times a second."""
        if self._errors.get(info_hash) != message:
            self._errors[info_hash] = message
            logger.error("Torrenthiba: %s", message)

    def _handle_torrent(self, alert: "lt.torrent_alert", info_hash: str) -> None:
        match alert:
            case lt.piece_finished_alert():
                self._errors.pop(info_hash, None)
                self._pieces.on_downloaded(info_hash, alert.piece_index)
            case lt.read_piece_alert():
                error = alert.error.value()
                self._pieces.on_read(info_hash, alert.piece, b"" if error else bytes(alert.buffer), error)
            case lt.save_resume_data_alert():
                self._answer("resume", info_hash, bytes(lt.write_resume_data_buf(alert.params)))
            case lt.save_resume_data_failed_alert():
                self._answer("resume", info_hash)
            case lt.torrent_checked_alert():
                if checked := self._checked.get(info_hash):
                    checked.set()
            case lt.tracker_announce_alert():
                if alert.event == lt.event_t.stopped:
                    self._signing_off.add(info_hash)
            case lt.tracker_reply_alert() | lt.tracker_error_alert():
                self._signing_off.discard(info_hash)
            case lt.torrent_paused_alert():
                self._running.discard(info_hash)
            case lt.torrent_resumed_alert():
                self._running.add(info_hash)
            case lt.torrent_error_alert() | lt.file_error_alert():
                self._note_error(info_hash, alert.error.message())
            case lt.fastresume_rejected_alert():
                logger.warning("A mentett állapot nem használható, a torrent fájljait újra ellenőrzöm.")
