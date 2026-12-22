"""iNSANE. Knowledge of the site comes from StremHU Source (author: Sappi, GPL-3.0)."""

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

# Identifiers in the category links; movies first, then series.
_HUNGARIAN = {"41", "27", "44", "8", "40", "47"}
_HD = {"27", "25", "40", "39"}
_UHD = {"44", "45", "47", "46"}


class Insane(Tracker):
    id = "insane"
    name = "iNSANE"
    base_url = "https://newinsane.info"
    page = "/details.php?id={id}"

    async def _log_in(self, http: httpx.AsyncClient, credentials: Credentials) -> httpx.Response:
        data = {"username": credentials.username, "password": credentials.password}
        return await http.post("/login.php", data=data)

    async def _search_page(self, query: Query, page: int) -> tuple[list[TrackerHit], bool]:
        params = {
            "search": query.text,
            "page": str(page - 1),
            "torart": "tor",
            "incldead": "1",
            "sort": "7",
            "type": "desc",
        }
        content = LexborHTMLParser((await self._get("/browse.php", params=params)).text)
        hits = self._read_rows(content.css(".torrenttable tbody .torrentrow"), self._read_row)
        return hits, content.css_first(".top.pager.center a.pagernextlink") is not None

    def _read_row(self, row: LexborNode) -> TrackerHit:
        category = url_parameter(attribute(row, 'a[href*="browse.php?cat="]'), "cat")
        torrent_id = url_parameter(attribute(row, '.torrentmain a[href*="details.php?id="]'), "id")
        download = attribute(row, f'.downloadlink a[href*="/download.php/{torrent_id}/"]')
        return TrackerHit(
            tracker_id=self.id,
            torrent_id=torrent_id,
            download_url=self._absolute(download),
            imdb_id=find_imdb_id(row),
            seeders=number(row.css_first(".data .leftborder")),
            hungarian=category in _HUNGARIAN,
            resolution=2160 if category in _UHD else 720 if category in _HD else 480,
            name=link_text(row, '.torrentmain a[href*="details.php?id="]'),
        )

    async def owed_seeds(self) -> dict[str, str | None]:
        page = await self._get_list("/hitnrun.php")
        return dict.fromkeys(url_parameters(page, 'td a[href*="details.php?id="]', "id"))
