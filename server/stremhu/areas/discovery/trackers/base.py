"""Közös alap a trackerekhez: bejelentkezés, korlátok, letöltés."""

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
    """Egy tracker. Az alosztály csak azt írja le, ami rá jellemző."""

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
        """Elküldi a belépési adatokat, és visszaadja a tracker válaszát."""

    @abstractmethod
    def _is_logged_out(self, response: httpx.Response) -> bool:
        """A válasz a bejelentkező oldal-e a kért tartalom helyett."""

    @abstractmethod
    async def _search_page(self, imdb_id: str, page: int) -> tuple[list[TrackerHit], bool]:
        """Egy oldalnyi találat, és hogy van-e következő oldal."""

    @abstractmethod
    async def owed_seeds(self) -> set[str]:
        """Azok a torrentek, amelyeket a tracker szerint még seedelni kell (hit and run).

        Ami ebben nincs benne, az törölhető. Ezért ha a válasz nem egyértelmű, hibát kell dobni.
        """

    async def search(self, imdb_id: str) -> list[TrackerHit]:
        hits: list[TrackerHit] = []
        for page in range(1, _MAX_PAGES + 1):
            found, has_next = await self._search_page(imdb_id, page)
            # A tracker keresője rokon címeket is visszaadhat.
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
        """Bejelentkezik a tárolt adatokkal. Hibás adatnál `NotAllowed`."""
        # Közvetlenül a HTTP-klienst használja, nem a `_get`-et: így a bejelentkezés közben kapott
        # bejelentkező oldal sosem indíthat újabb bejelentkezést.
        response = await self._log_in(self._http, self._credentials)
        if self._is_logged_out(response):
            self._rejected_at = time.monotonic()
            raise NotAllowed(f"A(z) {self.name} nem fogadta el a bejelentkezési adatokat.")
        self._rejected_at = None
        self._logins += 1

    async def close(self) -> None:
        await self._http.aclose()

    async def _get(self, url: str, *, max_bytes: int | None = None, **kwargs: Any) -> httpx.Response:
        """GET bejelentkezve. Lejárt munkamenetnél egyszer újra belép, és megismétli a kérést."""
        logins = self._logins
        response = await self._send(url, max_bytes, kwargs)
        if not self._is_logged_out(response):
            return response
        async with self._login_lock:
            if self._logins == logins:  # amíg a zárra vártunk, más még nem lépett be
                self._check_login_pause()
                await self.log_in()
        response = await self._send(url, max_bytes, kwargs)
        if self._is_logged_out(response):
            raise Unavailable(f"A(z) {self.name} belépés után is a bejelentkező oldalt adja.")
        return response

    def _check_login_pause(self) -> None:
        """Elutasított adatokkal nem próbálkozunk minden keresésnél: a tracker zárolhatná a fiókot."""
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
        """Átirányítás sem vihet más oldalra vagy titkosítatlan kapcsolatra: a kérés sütit visz magával."""
        host = request.url.host
        if request.url.scheme != "https" or not (host == self._host or host.endswith(f".{self._host}")):
            raise Unavailable(f"A(z) {self.name} idegen címre irányított át.")
