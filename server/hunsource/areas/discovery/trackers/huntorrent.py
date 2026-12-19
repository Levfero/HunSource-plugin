"""HunTorrent. Knowledge of the site comes from StremHU Source (author: ntamas94, GPL-3.0)."""

from typing import Any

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
from hunsource.core.texts import Text

_LOGIN_API = "/login/api/login"


class HunTorrent(Tracker):
    id = "huntorrent"
    name = "HunTorrent"
    base_url = "https://huntorrent.org"
    page = "/torrent/huntorrent/{id}"
    login_page = "/login/"
    # After a failed attempt the site asks for a captcha until someone logs in by hand.
    login_advice = Text("Ha az adatok jók, lépj be egyszer böngészőből, mert az oldal captchát kérhet.")
    max_parallel = 3

    async def _log_in(self, http: httpx.AsyncClient, credentials: Credentials) -> httpx.Response:
        form = LexborHTMLParser((await http.get(self.login_page)).text)
        # Without the token it would certainly be refused, and that alone is enough to bring on the captcha.
        token = attribute(form, 'input[name="csrf_token"]', "value")
        data = {
            "action": "login",
            "return_url": "/index.php",
            "csrf_token": token,
            "username": credentials.username,
            "password": credentials.password,
        }
        return await http.post(_LOGIN_API, data=data)

    def _is_logged_out(self, response: httpx.Response) -> bool:
        if response.url.path == _LOGIN_API:
            answer = _login_answer(response)
            return answer is None or answer.get("wrong") is True or not response.is_success
        if response.url.path.startswith("/login"):
            return True
        # The site may also show the login form on the requested address, without a redirect.
        is_page = response.headers.get("content-type", "").startswith("text/html")
        return is_page and "loginForm" in response.text

    def _read_refusal(self, response: httpx.Response) -> str:
        answer = _login_answer(response)
        if answer is None:  # a page instead of JSON, e.g. from a protection in front of the site
            title = LexborHTMLParser(response.text).css_first("title")
            return title.text() if title else ""
        # It is not known which field has the explanation, so all the texts are shown, without their HTML.
        texts = " ".join(value for value in answer.values() if isinstance(value, str))
        body = LexborHTMLParser(texts).body
        return body.text(separator=" ") if body else ""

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
        content = LexborHTMLParser((await self._get("/browse/", params=params)).text)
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


def _login_answer(response: httpx.Response) -> dict[str, Any] | None:
    """The login answers with JSON. `None`: it is something else."""
    try:
        answer = response.json()
    except ValueError:
        return None
    return answer if isinstance(answer, dict) else None
