"""HunTorrent. Knowledge of the site comes from StremHU Source (author: ntamas94, GPL-3.0)."""

import httpx2 as httpx
from selectolax.lexbor import LexborHTMLParser, LexborNode

from hunsource.areas.discovery._model import Credentials, Query, TrackerHit
from hunsource.areas.discovery.trackers._pages import (
    UnreadableError,
    attribute,
    find_attribute,
    find_imdb_id,
    link_text,
    number,
    path_part,
)
from hunsource.areas.discovery.trackers.base import Tracker
from hunsource.core.errors import NotAllowed, Unavailable
from hunsource.core.texts import Text

_LIST = "/browse/"
_ACTIVITY = "/activity"
_MAX_ACTIVITY_PAGES = 20
_SIGN_OF_LOGIN = 'a[href$="/logout.php"]'  # only there for those who are logged in
_LINKS = 'a[href*="/details/"], a[href*="/torrent/"], a[href*="/details.php?id="]'
_REMAINING_PREFIX = "Hátralévő:"


class HunTorrent(Tracker):
    id = "huntorrent"
    name = "HunTorrent"
    base_url = "https://huntorrent.org"
    page = "/torrent/huntorrent/{id}"
    login_page = "/login/"
    # The login form has a test (Cloudflare Turnstile) that only a person can pass.
    needs_cookie = True
    login_advice = Text("A süti lejárhatott: lépj be újra a böngésződben, és add meg az újat.")
    max_parallel = 3

    async def _log_in(self, http: httpx.AsyncClient, credentials: Credentials) -> httpx.Response:
        if not credentials.cookie:
            raise NotAllowed("A HunTorrentre csak böngészőben lehet belépni. Add meg annak a sütijét.")
        self._use_cookie()
        response = await http.get(_LIST)
        is_certain = LexborHTMLParser(response.text).css_first(_SIGN_OF_LOGIN) is not None
        if not is_certain and not self._is_logged_out(response):
            # E.g. maintenance, or a protection in front of the site. The cookie may still be good.
            raise Unavailable(
                "A HunTorrent váratlan oldalt adott, ezért nem tudni, jó-e a süti. (HTTP {status})",
                status=response.status_code,
            )
        return response

    def _is_logged_out(self, response: httpx.Response) -> bool:
        if response.url.path.startswith(self.login_page):
            return True
        # The site may also show the login form on the requested address, without a redirect.
        is_page = response.headers.get("content-type", "").startswith("text/html")
        return is_page and "loginForm" in response.text

    async def _search_page(self, query: Query, page: int) -> tuple[list[TrackerHit], bool]:
        params = {
            "xyz": "yes",
            "search": query.text,
            "incldead": "1",
            "sort": "7",
            "type": "desc",
            "page": str(page),
            # Without this the page is only an empty frame, and the browser loads the results.
            "server_search": "1",
        }
        content = LexborHTMLParser((await self._get(_LIST, params=params)).text)
        # The account's settings decide which of the two layouts is used.
        hits = self._read_rows(content.css("tr.torrent-row"), self._read_row)
        hits += self._read_rows(content.css("div.poster-item"), self._read_poster)
        pages = [
            httpx.URL(link.attributes.get("href") or "").params.get("page", "")
            for link in content.css("a.ht-pager-btn")
        ]
        return hits, any(other.isdigit() and int(other) > page for other in pages)

    def _read_row(self, row: LexborNode) -> TrackerHit:
        seeders = row.attributes.get("data-seeders") or ""
        return self._hit(
            row,
            torrent_id=row.attributes.get("data-torrent-id") or "",
            download=attribute(row, '.torrent-meta a[href*="/download/"]'),
            category=find_attribute(row, ".torrent-category img", "alt") or "",
            seeders=int(seeders) if seeders.isdigit() else 0,
        )

    def _read_poster(self, poster: LexborNode) -> TrackerHit:
        category = poster.css_first(".poster-category span")
        seeders = [
            number(stat.css_first(".poster-stat-value"))
            for stat in poster.css(".poster-stat")
            if (label := stat.css_first(".poster-stat-label")) and "seed" in label.text().lower()
        ]
        return self._hit(
            poster,
            torrent_id=(poster.attributes.get("id") or "").removeprefix("poster-"),
            download=attribute(poster, '.poster-actions a[href*="/download/"]'),
            category=category.text() if category else "",
            seeders=seeders[0] if seeders else 0,
        )

    def _hit(
        self, node: LexborNode, *, torrent_id: str, download: str, category: str, seeders: int
    ) -> TrackerHit:
        if not torrent_id.isdigit():
            raise UnreadableError("torrent_id")
        parts = category.strip().lower().split("/")  # e.g. "Sorozat/HD/Magyar"
        return TrackerHit(
            tracker_id=self.id,
            torrent_id=torrent_id,
            download_url=self._absolute(download),
            imdb_id=find_imdb_id(node),
            seeders=seeders,
            hungarian="magyar" in parts,
            resolution=720 if "hd" in parts else None if "cam" in parts else 480,
            name=link_text(node, _LINKS),
        )

    async def owed_seeds(self) -> dict[str, str | None]:
        return await self._activity("debts")

    async def settled_seeds(self) -> set[str]:
        return set(await self._activity("completed"))

    async def _activity(self, view: str) -> dict[str, str | None]:
        first = await self._get_list(_ACTIVITY, params={"view": view, "p": "1"})
        found = _activity_rows(first)
        pages = _activity_pages(first)
        for current in range(2, pages + 1):
            next_page = await self._get_list(_ACTIVITY, params={"view": view, "p": str(current)})
            found |= _activity_rows(next_page)
        return found


def _activity_pages(page: LexborHTMLParser) -> int:
    pager = page.css_first("nav.list-pagination")
    raw = pager.attributes.get("data-pages") if pager else None
    if raw is None:
        return 1
    if not raw.isdigit() or not (1 <= int(raw) <= _MAX_ACTIVITY_PAGES):
        raise Unavailable("A HunTorrent seedkötelezettség-listája nem olvasható.")
    return int(raw)


def _activity_rows(page: LexborHTMLParser) -> dict[str, str | None]:
    table = page.css_first("table.seed-obligations-table")
    if table is None:
        raise Unavailable("A HunTorrent seedkötelezettség-listája nem olvasható.")
    found: dict[str, str | None] = {}
    for row in table.css("tbody tr"):
        if not row.css_first("td"):
            continue
        found[_activity_id(row)] = _time_left(row)
    return found


def _activity_id(row: LexborNode) -> str:
    link = row.css_first(_LINKS)
    if link is None:
        raise Unavailable("A HunTorrent seedkötelezettség-listája nem olvasható.")
    address = httpx.URL(link.attributes.get("href") or "")
    torrent_id = address.params.get("id")
    if not torrent_id:
        for prefix in ("/details/", "/torrent/huntorrent/"):
            if prefix in address.path:
                torrent_id = path_part(address.path, prefix)
                break
    if not torrent_id or not torrent_id.isdigit():
        raise Unavailable("A HunTorrent seedkötelezettség-listája nem olvasható.")
    return torrent_id


def _time_left(row: LexborNode) -> str | None:
    for note in row.css("small"):
        text = note.text(strip=True)
        if text.startswith(_REMAINING_PREFIX):
            return text.removeprefix(_REMAINING_PREFIX).strip() or None
    return None
