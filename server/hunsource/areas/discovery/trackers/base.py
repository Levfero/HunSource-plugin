"""What all trackers share: login, limits, downloading."""

import asyncio
import logging
import time
from abc import ABC, abstractmethod
from collections.abc import Callable, Iterable
from dataclasses import replace
from typing import Any, ClassVar
from urllib.parse import quote

import httpx2 as httpx
from selectolax.lexbor import LexborHTMLParser, LexborNode

from hunsource.areas.discovery._model import Credentials, Query, TrackerHit
from hunsource.areas.discovery.trackers._pages import UnreadableError, read_cookies
from hunsource.core.errors import NotAllowed, Unavailable
from hunsource.core.texts import Text

logger = logging.getLogger(__name__)

_MAX_PAGES = 5
_ENOUGH_HITS = 100
_MAX_TORRENT_BYTES = 48 * 1024 * 1024
_REJECTED_LOGIN_PAUSE_SECONDS = 600
_FAILURES_BEFORE_REST = 2
_REST_SECONDS = 120
_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36"
}


class Tracker(ABC):
    """A tracker. A subclass only describes what is specific to it."""

    id: ClassVar[str]
    name: ClassVar[str]
    base_url: ClassVar[str]
    page: ClassVar[str]  # of a torrent, with `{id}` in it
    login_page: ClassVar[str] = "/login.php"  # where the tracker sends visitors who are not logged in
    login_action: ClassVar[str] = "/login.php"  # where the form on that page sends the name and the password
    login_form: ClassVar[str | None] = None  # a part of its code, if it also comes without a redirect
    list_page: ClassVar[str] = "/browse.php"  # the torrents; only for those who are logged in
    sign_of_login: ClassVar[str] = "body"  # what is on it for them; any page will do if it is not known
    max_parallel: ClassVar[int] = 4
    searches_names: ClassVar[bool] = True
    is_hungarian: ClassVar[bool] = True  # its users mostly upload Hungarian subtitles
    has_two_factor: ClassVar[bool] = False  # `Credentials.totp_secret` is used
    has_details: ClassVar[bool] = False  # `details` is implemented
    needs_whole_torrent: ClassVar[bool] = False  # its rules require downloading the whole torrent
    needs_cookie: ClassVar[bool] = False  # only a person can log in, so the password is not even tried

    def __init__(self, credentials: Credentials, transport: httpx.AsyncBaseTransport | None = None) -> None:
        self.credentials = credentials
        self._uses_cookie = False  # the session is that of the user's browser
        self.has_new_cookie = False  # the site has replaced it, so `credentials` has to be saved again
        self._host = httpx.URL(self.base_url).host
        self._http = httpx.AsyncClient(
            base_url=self.base_url,
            headers=_HEADERS | ({"User-Agent": credentials.user_agent} if credentials.user_agent else {}),
            follow_redirects=True,
            timeout=20,
            transport=transport,
            event_hooks={"request": [self._check_target]},
        )
        self._parallel = asyncio.Semaphore(self.max_parallel)
        self._login_lock = asyncio.Lock()
        self._logins = 0
        self._rejected_at: float | None = None
        self._failures = 0
        self._resting_until = 0.0

    async def _log_in(self, http: httpx.AsyncClient, credentials: Credentials) -> httpx.Response:
        """Sends the credentials and returns the tracker's response."""
        data = {"username": credentials.username, "password": credentials.password}
        return await http.post(self.login_action, data=data)

    def _is_logged_out(self, response: httpx.Response) -> bool:
        """Whether the response is the login page instead of the requested content."""
        at_login = response.url.path.startswith((self.login_page, self.login_action))
        if at_login or response.status_code == 401:
            return True
        is_page = response.headers.get("content-type", "").startswith("text/html")
        return self.login_form is not None and is_page and self.login_form in response.text

    @abstractmethod
    async def _search_page(self, query: Query, page: int) -> tuple[list[TrackerHit], bool]:
        """One page of results (counted from 1), and whether there is a next page."""

    @abstractmethod
    async def owed_seeds(self) -> dict[str, str | None]:
        """The torrents that still have to be seeded according to the tracker (hit and run), and for how long,
        in the tracker's own words if it tells.

        Anything not in this set may be deleted. If the response is not clear, raise an error.
        """

    async def settled_seeds(self) -> set[str]:
        """The torrents that do not have to be seeded any more, if the tracker tells (most do not)."""
        return set()

    async def search(self, query: Query) -> list[TrackerHit]:
        """The matching torrents. After repeated failures the tracker gets some rest."""
        if query.by_name and not self.searches_names:
            return []
        if time.monotonic() < self._resting_until:
            raise Unavailable(
                "A(z) {tracker} többször hibázott, ezért két percig kihagyom.", tracker=self.name
            )
        try:
            hits = await self._search_all(query)
        except NotAllowed:
            raise  # rejected logins have a pause of their own
        except Exception:
            self._failures += 1
            if self._failures >= _FAILURES_BEFORE_REST:
                self._resting_until = time.monotonic() + _REST_SECONDS
            raise
        self._failures = 0
        return hits

    async def _search_all(self, query: Query) -> list[TrackerHit]:
        hits: list[TrackerHit] = []
        for page in range(1, _MAX_PAGES + 1):
            found, has_next = await self._search_page(query, page)
            # The tracker's search may also return related titles.
            hits += [hit for hit in found if query.by_name or hit.imdb_id == query.text]
            if not has_next or len(hits) >= _ENOUGH_HITS:
                break
        return hits

    async def details(self, torrent_id: str) -> str:
        """The technical details written by the uploader, as text or HTML."""
        raise NotImplementedError

    async def download(self, url: str) -> bytes:
        return (await self._get(url, max_bytes=_MAX_TORRENT_BYTES)).content

    async def log_in(self) -> None:
        """Logs in with the password, and if that is refused, with the cookie of the user's browser.

        Raises `NotAllowed` if neither is good.
        """
        # Read in advance, so that a wrong one turns out before it is needed.
        cookies = read_cookies(self.credentials.cookie) if self.credentials.cookie else {}
        # Uses the HTTP client directly instead of `_get`: this way a login page received during login
        # can never start another login.
        if not (await self._takes_password() or await self._takes_cookie(cookies)):
            raise NotAllowed(self._rejected_message)
        self._rejected_at = None
        self._logins += 1

    async def _takes_password(self) -> bool:
        if self.needs_cookie:
            return False
        self._start_session({})
        response = await self._log_in(self._http, self.credentials)
        if response.is_server_error:
            raise Unavailable("A(z) {tracker} most nem tud beléptetni.", tracker=self.name)
        return self._lets_in(response, "jelszó")

    async def _takes_cookie(self, cookies: dict[str, str]) -> bool:
        if not cookies:
            return False
        self._start_session(cookies)
        response = await self._http.get(self.list_page)
        is_certain = response.is_success and LexborHTMLParser(response.text).css_first(self.sign_of_login)
        if not is_certain and not self._is_logged_out(response):
            # E.g. maintenance, or a protection in front of the site. The cookie may still be good.
            raise Unavailable(
                "A(z) {tracker} váratlan oldalt adott, ezért nem tudni, jó-e a süti. (HTTP {status})",
                tracker=self.name,
                status=response.status_code,
            )
        return self._lets_in(response, "süti")

    def _lets_in(self, response: httpx.Response, what: str) -> bool:
        if is_refused := response.is_client_error or self._is_logged_out(response):
            # Even if there is still the cookie: the same password must not be sent again with every search.
            self._rejected_at = time.monotonic()
            logger.warning("Elutasított belépés: %s, %s (HTTP %s)", self.id, what, response.status_code)
        return not is_refused

    async def close(self) -> None:
        await self._http.aclose()

    @classmethod
    def page_of(cls, torrent_id: str) -> str:
        """Where the user can look at the torrent on the tracker's site."""
        return cls.base_url + cls.page.format(id=quote(torrent_id, safe=""))

    @property
    def username(self) -> str:
        return self.credentials.username

    @property
    def _rejected_message(self) -> Text:
        if self.credentials.cookie:
            advice = Text("A süti lejárhatott: lépj be újra a böngésződben, és add meg az újat.")
        else:
            advice = Text("Ha a böngésződben be tudsz lépni, add meg annak a sütijét is.")
        message = Text("A(z) {tracker} nem fogadta el a bejelentkezési adatokat.", tracker=self.name)
        return Text("{message} {advice}", message=message, advice=advice)

    def _absolute(self, link: str) -> str:
        return str(httpx.URL(self.base_url).join(link))

    async def _get_page(self, url: str, **kwargs: Any) -> LexborHTMLParser:
        return LexborHTMLParser((await self._get(url, **kwargs)).text)

    async def _get_list(self, url: str, **kwargs: Any) -> LexborHTMLParser:
        """A page where a missing item has consequences: accepts nothing but the page asked for."""
        response = await self._get(url, **kwargs)
        if response.url.path != url:
            logger.warning("Nem olvasható lista: %s %s -> %s", self.id, url, response.url.path)
            raise Unavailable("A(z) {tracker} listája nem olvasható: {url}", tracker=self.name, url=url)
        return LexborHTMLParser(response.text)

    def _read_rows(
        self, rows: Iterable[LexborNode], read: Callable[[LexborNode], TrackerHit | None]
    ) -> list[TrackerHit]:
        """Reads the results row by row; `read` returns `None` for rows that do not matter.

        An odd row is skipped. If nothing can be read, that is an error: it must not look like a search
        without results.
        """
        hits: list[TrackerHit] = []
        unreadable = 0
        for row in rows:
            try:
                hit = read(row)
            except UnreadableError:
                unreadable += 1
            else:
                hits += [hit] if hit else []
        if unreadable and not hits:
            raise Unavailable(
                "A(z) {tracker} oldala megváltozott, a találatok nem olvashatók.", tracker=self.name
            )
        return hits

    async def _get(self, url: str, *, max_bytes: int | None = None, **kwargs: Any) -> httpx.Response:
        """GET while logged in. Logs in once if there is no session yet, or it has expired."""
        logins = self._logins
        response = await self._send(url, max_bytes, kwargs) if logins else None
        if response is None or self._is_logged_out(response):
            async with self._login_lock:
                if self._logins == logins:  # nobody else logged in while we waited for the lock
                    self._check_login_pause()
                    await self.log_in()
            response = await self._send(url, max_bytes, kwargs)
            if self._is_logged_out(response):
                raise Unavailable(
                    "A(z) {tracker} belépés után is a bejelentkező oldalt adja.", tracker=self.name
                )
        if not response.is_success:  # it must not look like a search without results
            raise Unavailable(
                "A(z) {tracker} hibaoldalt adott. (HTTP {status})",
                tracker=self.name,
                status=response.status_code,
            )
        self._follow_cookie()
        return response

    def _start_session(self, cookies: dict[str, str]) -> None:
        """With the cookies of the user's browser, or with none if the password is used."""
        self._uses_cookie = bool(cookies)
        self._http.cookies.clear()
        for name, value in cookies.items():
            self._http.cookies.set(name, value, domain=self._host)

    def _follow_cookie(self) -> None:
        """Sites may replace the cookie at any time, and the old one would be of no use after a restart."""
        if not self._uses_cookie:
            return
        # What the site has set comes later than what the user gave, even under the same name.
        latest = {cookie.name: cookie.value for cookie in self._http.cookies.jar if cookie.value}
        if latest != read_cookies(self.credentials.cookie or ""):
            text = "; ".join(f"{name}={value}" for name, value in latest.items())
            self.credentials = replace(self.credentials, cookie=text)
            self.has_new_cookie = True
            self._start_session(latest)

    def _check_login_pause(self) -> None:
        """Does not retry rejected credentials on every search: the tracker could lock the account."""
        if self._rejected_at is None:
            return
        if time.monotonic() - self._rejected_at < _REJECTED_LOGIN_PAUSE_SECONDS:
            raise NotAllowed("{message} 10 percig nem próbálom újra.", message=self._rejected_message)

    async def _send(self, url: str, max_bytes: int | None, kwargs: dict[str, Any]) -> httpx.Response:
        async with self._parallel, self._http.stream("GET", url, **kwargs) as response:
            content = bytearray()
            async for chunk in response.aiter_bytes():
                content += chunk
                if max_bytes is not None and len(content) > max_bytes:
                    raise Unavailable("A(z) {tracker} válasza túl nagy.", tracker=self.name)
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
            raise Unavailable("A(z) {tracker} idegen címre irányított át.", tracker=self.name)
