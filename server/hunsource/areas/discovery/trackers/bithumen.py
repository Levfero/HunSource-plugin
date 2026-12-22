"""BitHUmen. Knowledge of the site comes from StremHU Source (author: Sappi, GPL-3.0)."""

import httpx2 as httpx
from selectolax.lexbor import LexborHTMLParser, LexborNode

from hunsource.areas.discovery._model import Credentials, Query, TrackerHit
from hunsource.areas.discovery.trackers._pages import (
    attribute,
    find_imdb_id,
    link_text,
    number,
    url_parameter,
    url_parameters,
)
from hunsource.areas.discovery.trackers.base import Tracker

# Identifiers in the category links: SD movies, HD movies, SD series, HD series.
_HUNGARIAN = {"23", "31", "32", "35"}
_HD = {"31", "28", "35", "36"}


class Bithumen(Tracker):
    id = "bithumen"
    name = "BitHUmen"
    base_url = "https://bithumen.be"
    page = "/details.php?id={id}"

    async def _log_in(self, http: httpx.AsyncClient, credentials: Credentials) -> httpx.Response:
        data = {"username": credentials.username, "password": credentials.password, "returnto": "/"}
        return await http.post("/takelogin.php", data=data)

    def _is_logged_out(self, response: httpx.Response) -> bool:
        return response.status_code == 401 or super()._is_logged_out(response)

    async def _search_page(self, query: Query, page: int) -> tuple[list[TrackerHit], bool]:
        params = {"genre": "0", "search": query.text, "page": str(page - 1)}
        content = LexborHTMLParser((await self._get("/browse.php", params=params)).text)
        hits = self._read_rows(content.css("#torrenttable tbody tr")[1:], self._read_row)
        has_next = any(
            "Tovább" in node.text() and node.parent is not None and node.parent.tag == "a"
            for node in content.css("#pagertop b")
        )
        return hits, has_next

    def _read_row(self, row: LexborNode) -> TrackerHit | None:
        cells = row.css("td")
        if len(cells) < 9:
            return None
        category = url_parameter(attribute(cells[0], "a"), "cat")
        return TrackerHit(
            tracker_id=self.id,
            torrent_id=url_parameter(attribute(cells[1], 'a[href*="details.php?id="]'), "id"),
            download_url=self._absolute(attribute(cells[1], 'a[href*="download.php/"]')),
            imdb_id=find_imdb_id(cells[1]),
            seeders=number(cells[7]),
            hungarian=category in _HUNGARIAN,
            resolution=720 if category in _HD else 480,
            name=link_text(cells[1], 'a[href*="details.php?id="]'),
        )

    async def owed_seeds(self) -> dict[str, str | None]:
        home = await self._get_list("/index.php")
        user_id = url_parameter(attribute(home, '#status a[href*="/userdetails.php?"]'), "id")
        page = await self._get_list("/hitnrun.php", params={"id": user_id, "hnr": "1"})
        return dict.fromkeys(url_parameters(page, 'td a[href*="/details.php?id="]', "id"))
