"""What all trackers share: login, limits, downloading."""

import asyncio
import time
from abc import ABC, abstractmethod
from typing import Any, ClassVar

import httpx2 as httpx

from stremhu.areas.discovery._model import Credentials, TrackerHit
from stremhu.core.errors import NotAllowed, Unavailable

_MAX_PAGES = 5
_MAX_TORRENT_BYTES = 48 * 1024 * 1024
_REJECTED_LOGIN_PAUSE_SECONDS = 600
_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36"
}


class Tracker(ABC):
    """A tracker. A subclass only describes what is specific to it."""

    id: ClassVar[str]
    name: ClassVar[str]
    base_url: ClassVar[str]

    def __init__(self, credentials: Credentials, transport: httpx.AsyncBaseTransport | None = None) -> None:
        self._credentials = credentials
        self._host = httpx.URL(self.base_url).host
        self._http = httpx.AsyncClient(
            base_url=self.base_url,
            headers=_HEADERS,
            follow_redirects=True,
            timeout=20,
            transport=transport,
            event_hooks={"request": [self._check_target]},
        )
        self._parallel = asyncio.Semaphore(4)
        self._login_lock = asyncio.Lock()
        self._logins = 0
        self._rejected_at: float | None = None

    @abstractmethod
    async def _log_in(self, http: httpx.AsyncClient, credentials: Credentials) -> httpx.Response:
        """Sends the credentials and returns the tracker's response."""

    @abstractmethod
    def _is_logged_out(self, response: httpx.Response) -> bool:
        """Whether the response is the login page instead of the requested content."""

    @abstractmethod
    async def _search_page(self, imdb_id: str, page: int) -> tuple[list[TrackerHit], bool]:
        """One page of results, and whether there is a next page."""

    @abstractmethod
    async def owed_seeds(self) -> set[str]:
        """The torrents that still have to be seeded according to the tracker (hit and run).

        Anything not in this set may be deleted. If the response is not clear, raise an error.
        """

    async def search(self, imdb_id: str) -> list[TrackerHit]:
        hits: list[TrackerHit] = []
        for page in range(1, _MAX_PAGES + 1):
            found, has_next = await self._search_page(imdb_id, page)
            # The tracker's search may also return related titles.
            hits += [hit for hit in found if hit.imdb_id == imdb_id]
            if not has_next:
                break
        return hits

    async def download(self, url: str) -> bytes:
        response = await self._get(url, max_bytes=_MAX_TORRENT_BYTES)
        if not response.is_success:
            raise Unavailable(f"A(z) {self.name} nem adta oda a .torrent fájlt.")
        return response.content

    async def log_in(self) -> None:
        """Logs in with the stored credentials. Raises `NotAllowed` if they are wrong."""
        # Uses the HTTP client directly instead of `_get`: this way a login page received during login
        # can never start another login.
        response = await self._log_in(self._http, self._credentials)
        if self._is_logged_out(response):
            self._rejected_at = time.monotonic()
            raise NotAllowed(f"A(z) {self.name} nem fogadta el a bejelentkezési adatokat.")
        self._rejected_at = None
        self._logins += 1

    async def close(self) -> None:
        await self._http.aclose()

    async def _get(self, url: str, *, max_bytes: int | None = None, **kwargs: Any) -> httpx.Response:
        """GET while logged in. If the session has expired, logs in once and repeats the request."""
        logins = self._logins
        response = await self._send(url, max_bytes, kwargs)
        if not self._is_logged_out(response):
            return response
        async with self._login_lock:
            if self._logins == logins:  # nobody else logged in while we waited for the lock
                self._check_login_pause()
                await self.log_in()
        response = await self._send(url, max_bytes, kwargs)
        if self._is_logged_out(response):
            raise Unavailable(f"A(z) {self.name} belépés után is a bejelentkező oldalt adja.")
        return response

    def _check_login_pause(self) -> None:
        """Does not retry rejected credentials on every search: the tracker could lock the account."""
        if self._rejected_at is None:
            return
        if time.monotonic() - self._rejected_at < _REJECTED_LOGIN_PAUSE_SECONDS:
            raise NotAllowed(
                f"A(z) {self.name} nem fogadta el a bejelentkezési adatokat; 10 percig nem próbálom újra."
            )

    async def _send(self, url: str, max_bytes: int | None, kwargs: dict[str, Any]) -> httpx.Response:
        async with self._parallel, self._http.stream("GET", url, **kwargs) as response:
            content = bytearray()
            async for chunk in response.aiter_bytes():
                content += chunk
                if max_bytes is not None and len(content) > max_bytes:
                    raise Unavailable(f"A(z) {self.name} válasza túl nagy.")
            return httpx.Response(
                response.status_code,
                headers={"content-type": response.headers.get("content-type", "")},
                content=bytes(content),
                request=response.request,
                history=response.history,
            )

    async def _check_target(self, request: httpx.Request) -> None:
        """The request carries cookies: no redirect may lead to another site or to plain HTTP."""
        host = request.url.host
        if request.url.scheme != "https" or not (host == self._host or host.endswith(f".{self._host}")):
            raise Unavailable(f"A(z) {self.name} idegen címre irányított át.")
