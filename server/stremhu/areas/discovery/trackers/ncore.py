"""nCore. Knowledge of the site comes from StremHU Source (author: Sappi, GPL-3.0)."""

from typing import Any

import httpx2 as httpx
from selectolax.lexbor import LexborHTMLParser

from stremhu.areas.discovery._model import Credentials, TrackerHit
from stremhu.areas.discovery.trackers.base import Tracker
from stremhu.core.errors import Unavailable

_CATEGORIES = [
    *("xvid_hun", "xvid", "dvd_hun", "dvd", "dvd9_hun", "dvd9", "hd_hun", "hd"),
    *("xvidser_hun", "xvidser", "dvdser_hun", "dvdser", "hdser_hun", "hdser"),
]


class Ncore(Tracker):
    id = "ncore"
    name = "nCore"
    base_url = "https://ncore.pro"

    async def _log_in(self, http: httpx.AsyncClient, credentials: Credentials) -> httpx.Response:
        return await http.post("/login.php", data={"nev": credentials.username, "pass": credentials.password})

    def _is_logged_out(self, response: httpx.Response) -> bool:
        return response.url.path.endswith("/login.php")

    async def _search_page(self, imdb_id: str, page: int) -> tuple[list[TrackerHit], bool]:
        response = await self._get(
            "/torrents.php",
            params=[
                ("oldal", str(page)),
                ("miben", "imdb"),
                ("mire", imdb_id),
                ("miszerint", "seeders"),
                ("hogyan", "DESC"),
                ("jsons", "true"),
                ("tipus", "kivalasztottak_kozott"),
                *(("kivalasztott_tipus[]", category) for category in _CATEGORIES),
            ],
        )
        if "json" not in response.headers["content-type"] and not response.text.lstrip().startswith("{"):
            return self._no_results(response.text), False
        data: dict[str, Any] = response.json()
        hits = [
            TrackerHit(
                tracker_id=self.id,
                torrent_id=str(item["torrent_id"]),
                download_url=item["download_url"],
                imdb_id=item.get("imdb_id") or None,
                seeders=int(item.get("seeders") or 0),
                hungarian="hun" in item.get("category", ""),
            )
            for item in data.get("results") or []
        ]
        has_next = page * int(data.get("perpage") or 1) < int(data.get("total_results") or 0)
        return hits, has_next

    async def owed_seeds(self) -> set[str]:
        response = await self._get("/hitnrun.php", params={"showall": "false"})
        content = LexborHTMLParser(response.text).css_first("#main_tartalom")
        if not response.is_success or content is None:
            raise Unavailable("Az nCore hit and run listája nem olvasható.")
        links = [link.attributes.get("href") or "" for link in content.css('a[href*="action=details"]')]
        ids = {httpx.URL(link).params.get("id", "") for link in links}
        if "" in ids:
            raise Unavailable("Az nCore hit and run listája megváltozott.")
        return ids

    def _no_results(self, page: str) -> list[TrackerHit]:
        """When there are no results, nCore sends an HTML page instead of JSON."""
        message = LexborHTMLParser(page).css_first(".lista_mini_error")
        if message and message.text(strip=True) == "Nincs találat!":
            return []
        raise Unavailable("Az nCore váratlan választ adott.")
