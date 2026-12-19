"""HunTorrent. Knowledge of the site comes from StremHU Source (author: ntamas94, GPL-3.0)."""

import httpx2 as httpx
from selectolax.lexbor import LexborHTMLParser, LexborNode

from hunsource.areas.discovery._model import Credentials, Query, TrackerHit
from hunsource.areas.discovery.trackers._pages import (
    UnreadableError,
    attribute,
    find_attribute,
    find_imdb_id,
    number,
    path_part,
)
from hunsource.areas.discovery.trackers.base import Tracker
from hunsource.core.errors import NotAllowed, Unavailable
from hunsource.core.texts import Text

_LIST = "/browse/"
_SIGN_OF_LOGIN = 'a[href$="/logout.php"]'  # only there for those who are logged in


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
        )

    async def owed_seeds(self) -> dict[str, str | None]:
        page = await self._get_list("/seedkotelezettseg.php")
        ids: set[str] = set()
        # The slash matters: the header also has a userdetails.php?id= link.
        for link in page.css('a[href*="/torrent/"], a[href*="/details.php?id="]'):
            address = httpx.URL(link.attributes.get("href") or "")
            ids.add(address.params.get("id") or path_part(address.path, "/torrent/huntorrent/"))
        return dict.fromkeys(ids)
