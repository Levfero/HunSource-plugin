import asyncio
import logging
import time
from collections.abc import AsyncGenerator, Collection
from contextlib import aclosing
from dataclasses import dataclass

import httpx2 as httpx
from pydantic import BaseModel, Field

from hunsource.areas.cloud._torbox import StoredFile, TorBox, TorBoxError
from hunsource.areas.engine import Torrent, TorrentFile
from hunsource.core.cache import Cache
from hunsource.core.errors import InvalidRequest, Unavailable
from hunsource.core.log import describe
from hunsource.core.settings import SettingsStore

logger = logging.getLogger(__name__)

_LIST_SECONDS = 3  # the stream list does not wait longer
_FIND_SECONDS = 10  # nor does the player: the torrent can be started instead
_REST_SECONDS = 60  # after a failure nothing is asked for this long
_KNOWN_SECONDS = 600  # what the service has or lacks is not asked again for this long
_TRIES = 3  # without getting a single byte
_CHUNK = 256 * 1024
_MAX_REMEMBERED = 5000
_FAILURES = (httpx.HTTPError, TorBoxError, TimeoutError, KeyError, TypeError, ValueError)


class CloudSettings(BaseModel):
    torbox_api_key: str | None = Field(default=None, repr=False)
    # Only torrents of these trackers are given to the service, because it gets the key of the account too.
    upload_from: list[str] = Field(default=[], max_length=100)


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
        self._service: TorBox | None = None
        self._upload_from: frozenset[str] = frozenset()
        self._resting_until = float("-inf")
        self._uploads: set[asyncio.Task[None]] = set()
        self._forget()

    def _forget(self) -> None:
        self._known: Cache[frozenset[str], frozenset[str]] = Cache(
            max_entries=500, ttl_seconds=_KNOWN_SECONDS
        )
        self._files: Cache[str, list[StoredFile]] = Cache(max_entries=500, ttl_seconds=3600)
        self._links: Cache[StoredFile, str] = Cache(max_entries=500, ttl_seconds=2 * 3600)
        self._offered: dict[str, None] = {}
        self._lacking: dict[str, float] = {}  # until when it is believed

    async def start(self) -> None:
        self._use(await self._settings.load(CloudSettings))

    async def close(self) -> None:
        for upload in self._uploads:
            upload.cancel()
        await asyncio.gather(*self._uploads, return_exceptions=True)
        await self._http.aclose()

    @property
    def is_on(self) -> bool:
        return self._service is not None

    @property
    def upload_from(self) -> frozenset[str]:
        return self._upload_from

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
        await self._save(torbox_api_key=key)

    async def use_uploads(self, trackers: Collection[str]) -> None:
        await self._save(upload_from=sorted(set(trackers)))

    async def known(self, hashes: Collection[str]) -> frozenset[str]:
        """Which of these torrents can be played from the service."""
        service, wanted = self._service, frozenset(hashes)
        if service is None or not wanted or self._is_resting():
            return frozenset()
        try:
            async with asyncio.timeout(_LIST_SECONDS):
                return await self._known.get(wanted, lambda: self._ask(service, wanted))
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
        """Gives a torrent to the service in the background, if the administrator allows it."""
        service = self._service
        if service is None or tracker_id not in self._upload_from or torrent.info_hash in self._offered:
            return
        self._offered[torrent.info_hash] = None
        while len(self._offered) > _MAX_REMEMBERED:
            del self._offered[next(iter(self._offered))]
        upload = asyncio.create_task(self._upload(service, torrent))
        self._uploads.add(upload)
        upload.add_done_callback(self._uploads.discard)

    async def _ask(self, service: TorBox, hashes: frozenset[str]) -> frozenset[str]:
        found = await service.cached(hashes)
        for info_hash in found:
            self._lacking.pop(info_hash, None)
        self._note_lacking(hashes - found)
        return found

    def _note_lacking(self, hashes: Collection[str]) -> None:
        until = time.monotonic() + _KNOWN_SECONDS
        for info_hash in hashes:
            self._lacking.pop(info_hash, None)  # the oldest has to stay at the beginning
            self._lacking[info_hash] = until
        while len(self._lacking) > _MAX_REMEMBERED:
            del self._lacking[next(iter(self._lacking))]

    async def _upload(self, service: TorBox, torrent: Torrent) -> None:
        try:
            if torrent.info_hash in await service.cached([torrent.info_hash]):
                return  # the .torrent file, with the key of the tracker, is better kept here
            await service.upload(torrent.data)
        except TorBoxError as error:
            if error.code == "DUPLICATE_ITEM":
                return  # it is already downloading
            logger.warning("A TorBox nem vette át: %s (%s)", torrent.name, error.code)
        except _FAILURES as error:
            self._offered.pop(torrent.info_hash, None)  # the next playback tries again
            logger.warning("Nem sikerült feltölteni a TorBoxra: %s (%s)", torrent.name, describe(error))
        else:
            logger.info("Feltöltve a TorBoxra: %s", torrent.name)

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

    async def _save(self, **changes: object) -> None:
        settings = (await self._settings.load(CloudSettings)).model_copy(update=changes)
        await self._settings.save(settings)
        self._use(settings)

    def _use(self, settings: CloudSettings) -> None:
        key = settings.torbox_api_key
        self._service = TorBox(self._http, key) if key else None
        self._upload_from = frozenset(settings.upload_from)
        self._resting_until = float("-inf")
        self._forget()

    def _is_resting(self) -> bool:
        return time.monotonic() < self._resting_until

    def _rest(self, error: Exception) -> None:
        self._resting_until = time.monotonic() + _REST_SECONDS
        reason = error.code if isinstance(error, TorBoxError) else describe(error)
        logger.warning("A TorBox nem válaszol jól, egy percig nélküle megy tovább: %s", reason)


def _same_file(files: Collection[StoredFile], wanted: TorrentFile) -> StoredFile | None:
    same_size = [file for file in files if file.size == wanted.size]
    named = [file for file in same_size if file.name.rpartition("/")[2] == wanted.name]
    # Without the name, only a single candidate is certain.
    return named[0] if named else same_size[0] if len(same_size) == 1 else None
