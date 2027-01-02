import asyncio
import logging
import time
from collections.abc import AsyncGenerator, Collection, Mapping
from contextlib import aclosing
from dataclasses import dataclass

import httpx2 as httpx
from pydantic import BaseModel, Field

from hunsource.areas.cloud._torbox import StoredFile, TorBox, TorBoxError
from hunsource.areas.engine import Torrent, TorrentFile
from hunsource.core.cache import Cache, Latest
from hunsource.core.errors import InvalidRequest, Unavailable
from hunsource.core.log import describe
from hunsource.core.settings import SettingsStore
from hunsource.core.tasks import Background

logger = logging.getLogger(__name__)

_LIST_SECONDS = 3  # the stream list does not wait longer
_FIND_SECONDS = 10  # nor does the player: the torrent can be started instead
_REST_SECONDS = 60  # after a failure nothing is asked for this long
_KNOWN_SECONDS = 600  # what the service has or lacks is not asked again for this long
_OFFER_SECONDS = 24 * 3600  # a torrent is not given to the service again for this long
_TRIES = 3  # without getting a single byte
_MAX_FILES = 500  # the service has made a single ZIP of a thousand, although it was asked not to
_CHUNK = 256 * 1024
_MAX_REMEMBERED = 5000
_FAILURES = (httpx.HTTPError, TorBoxError, TimeoutError, KeyError, TypeError, ValueError)


class CloudSettings(BaseModel):
    torbox_api_key: str | None = Field(default=None, repr=False)
    # The service gets the torrents of every other tracker, with the key of the account in them.
    excluded_trackers: list[str] = []


@dataclass(frozen=True, slots=True)
class CloudFile:
    """A file that the service has."""

    info_hash: str
    stored: StoredFile


class Cloud:
    """Does nothing without a key. If the service fails, everything goes on as if it had nothing."""

    def __init__(self, settings: SettingsStore, transport: httpx.AsyncBaseTransport | None = None) -> None:
        self._settings = settings
        self._http = httpx.AsyncClient(
            timeout=10,  # after three tries the torrent takes over
            follow_redirects=True,
            headers={"User-Agent": "HunSource"},
            transport=transport,
        )
        self._offered: Latest[str, float] = Latest(_MAX_REMEMBERED)  # until when it is not given again
        self._tasks = Background()
        self._use(CloudSettings())

    def _forget(self) -> None:
        self._known: Cache[frozenset[str], frozenset[str]] = Cache(
            max_entries=500, ttl_seconds=_KNOWN_SECONDS
        )
        self._files: Cache[str, list[StoredFile]] = Cache(max_entries=500, ttl_seconds=3600)
        self._links: Cache[StoredFile, str] = Cache(max_entries=500, ttl_seconds=2 * 3600)
        self._lacking: Latest[str, float] = Latest(_MAX_REMEMBERED)  # until when it is believed

    async def start(self) -> None:
        self._use(await self._settings.load(CloudSettings))

    async def close(self) -> None:
        await self._tasks.close()
        await self._http.aclose()

    @property
    def is_on(self) -> bool:
        return self._service is not None

    @property
    def excluded_trackers(self) -> list[str]:
        """The trackers whose torrents are never given to the service."""
        return self._chosen.excluded_trackers

    async def set_key(self, key: str | None) -> None:
        """Turns the service on, or off with `None`."""
        if key is not None:
            try:
                is_paid = await TorBox(self._http, key).has_paid_plan()
            except TorBoxError as error:
                if error.code in ("BAD_TOKEN", "NO_AUTH", "AUTH_ERROR"):
                    raise InvalidRequest("A TorBox nem fogadta el ezt a kulcsot.") from None
                raise Unavailable("A TorBox most nem érhető el, így a kulcs nem ellenőrizhető.") from None
            except ValueError:  # it cannot even be sent, e.g. because of an accented letter
                raise InvalidRequest("A TorBox nem fogadta el ezt a kulcsot.") from None
            except httpx.HTTPError:
                raise Unavailable("A TorBox most nem érhető el, így a kulcs nem ellenőrizhető.") from None
            if not is_paid:
                raise InvalidRequest("Az ingyenes TorBox-csomaggal ez nem működik, előfizetés kell hozzá.")
        await self._change(torbox_api_key=key)

    async def exclude_trackers(self, trackers: list[str]) -> None:
        await self._change(excluded_trackers=trackers)

    async def _change(self, **changes: object) -> None:
        settings = self._chosen.model_copy(update=changes)
        await self._settings.save(settings)
        self._use(settings)

    async def known(self, sizes: Mapping[str, int]) -> frozenset[str]:
        """Which of these torrents can be played from the service. Needs their sizes by info hash."""
        service = self._service
        if service is None or not sizes or self._is_resting():
            return frozenset()
        try:
            async with asyncio.timeout(_LIST_SECONDS):
                return await self._known.get(frozenset(sizes), lambda: self._ask(service, sizes))
        except _FAILURES as error:
            self._rest(error)
            return frozenset()

    async def find(self, torrent: Torrent, file: TorrentFile) -> CloudFile | None:
        """The file if the service has it, ready to be read."""
        service = self._service
        # The list has just asked about it, so what is missing starts from the torrent without a delay.
        if self._lacking.get(torrent.info_hash, 0) > time.monotonic():
            return None
        if service is None or (self._is_resting() and self._files.peek(torrent.info_hash) is None):
            return None
        try:
            async with asyncio.timeout(_FIND_SECONDS):
                files = await self._files.get(
                    torrent.info_hash, lambda: service.files(torrent.info_hash), keep=bool
                )
                if not files:
                    self._note_lacking([torrent.info_hash])
                if (stored := _same_file(files, file)) is None:
                    return None
                await self._links.get(stored, lambda: service.link(stored))
        except _FAILURES as error:
            self._files.forget(torrent.info_hash)  # it may have been deleted from the account
            self._rest(error)
            return None
        return CloudFile(torrent.info_hash, stored)

    async def read(self, file: CloudFile, start: int, end: int) -> AsyncGenerator[bytes]:
        """The bytes from `start` to `end`, both included. Raises `Unavailable` if it cannot go on."""
        position, failures = start, 0
        while position <= end:
            try:
                async with aclosing(self._read_once(file.stored, position, end)) as chunks:
                    async for chunk in chunks:
                        position += len(chunk)
                        failures = 0
                        yield chunk
                if position <= end:
                    raise httpx.ReadError("The answer was too short.")
            except _FAILURES as error:
                failures += 1
                self._links.forget(file.stored)  # it may have expired
                logger.info("Megszakadt az olvasás a TorBoxról: %s", describe(error))
                if failures == _TRIES:
                    self._files.forget(file.info_hash)
                    self._rest(error)
                    raise Unavailable("A TorBox most nem adja a videót.") from None

    def offer(self, tracker_id: str, torrent: Torrent) -> None:
        """Somebody is watching a video of this torrent. The others in it may come from the service later."""
        now = time.monotonic()
        if (
            self._service
            and tracker_id not in self.excluded_trackers
            and len(torrent.files) < _MAX_FILES
            and not self._is_resting()
            and self._offered.get(torrent.info_hash, now) <= now
        ):
            self._offered[torrent.info_hash] = now + _OFFER_SECONDS
            self._tasks.start(self._upload(self._service, torrent), name="upload")

    async def _upload(self, service: TorBox, torrent: Torrent) -> None:
        wanted = torrent.info_hash
        try:
            # Each upload is another whole download for the tracker, even if TorBox fails to process it.
            if await self._ask(service, {wanted: torrent.size}) or await service.is_waiting_for(wanted):
                return
            await service.upload(torrent.data)
            logger.info("Átadva a TorBoxnak: %s", torrent.name)
        except _FAILURES as error:
            logger.warning("A TorBox nem vette át ezt: %s (%s)", torrent.name, _reason(error))

    async def _ask(self, service: TorBox, sizes: Mapping[str, int]) -> frozenset[str]:
        there = await service.cached(sizes)
        # A torrent of many files may only be there as a single ZIP, which is larger, and cannot be played.
        found = frozenset(info_hash for info_hash, size in there.items() if size <= sizes.get(info_hash, 0))
        for info_hash in found:
            self._lacking.pop(info_hash, None)
        self._note_lacking(sizes.keys() - found)
        return found

    def _note_lacking(self, hashes: Collection[str]) -> None:
        until = time.monotonic() + _KNOWN_SECONDS
        for info_hash in hashes:
            self._lacking[info_hash] = until

    async def _read_once(self, stored: StoredFile, start: int, end: int) -> AsyncGenerator[bytes]:
        service = self._service
        if service is None:
            raise TorBoxError("turned off")
        async with asyncio.timeout(_FIND_SECONDS):
            link = await self._links.get(stored, lambda: service.link(stored))
        headers = {"Range": f"bytes={start}-{end}", "Accept-Encoding": "identity"}
        async with self._http.stream("GET", link, headers=headers) as response:
            response.raise_for_status()
            if response.status_code != httpx.codes.PARTIAL_CONTENT and start > 0:
                raise TorBoxError("no ranges")  # it would be another part of the video
            left = end - start + 1
            async for chunk in response.aiter_raw(_CHUNK):
                yield chunk[:left]
                left -= len(chunk)
                if left <= 0:
                    return

    def _use(self, settings: CloudSettings) -> None:
        self._chosen = settings
        key = settings.torbox_api_key
        self._service = TorBox(self._http, key) if key else None
        self._resting_until = float("-inf")
        self._forget()

    def _is_resting(self) -> bool:
        return time.monotonic() < self._resting_until

    def _rest(self, error: Exception) -> None:
        self._resting_until = time.monotonic() + _REST_SECONDS
        logger.warning("A TorBox nem válaszol jól, egy percig nélküle megy tovább: %s", _reason(error))


def _reason(error: Exception) -> str:
    return error.code if isinstance(error, TorBoxError) else describe(error)


def _same_file(files: Collection[StoredFile], wanted: TorrentFile) -> StoredFile | None:
    same_size = [file for file in files if file.size == wanted.size]
    named = [file for file in same_size if file.name.rpartition("/")[2] == wanted.name]
    # Without the name, only a single candidate is certain.
    return named[0] if named else same_size[0] if len(same_size) == 1 else None
