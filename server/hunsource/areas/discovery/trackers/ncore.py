"""nCore. Knowledge of the site comes from StremHU Source (author: Sappi, GPL-3.0)."""

import asyncio
from typing import Any

import httpx2 as httpx
from selectolax.lexbor import LexborHTMLParser, LexborNode

from hunsource.areas.discovery._model import Credentials, Query, TrackerHit
from hunsource.areas.discovery._totp import one_time_code
from hunsource.areas.discovery.trackers._pages import url_parameters
from hunsource.areas.discovery.trackers.base import Tracker
from hunsource.core.errors import Unavailable

_CATEGORIES = [
    *("xvid_hun", "xvid", "dvd_hun", "dvd", "dvd9_hun", "dvd9", "hd_hun", "hd"),
    *("xvidser_hun", "xvidser", "dvdser_hun", "dvdser", "hdser_hun", "hdser"),
]

_DETAILS = 'a[href*="action=details"]'
_NOTHING_LEFT = "-"


class Ncore(Tracker):
    id = "ncore"
    name = "nCore"
    base_url = "https://ncore.pro"
    page = "/torrents.php?action=details&id={id}"
    list_page = "/torrents.php"
    has_two_factor = True
    has_details = True

    async def _log_in(self, http: httpx.AsyncClient, credentials: Credentials) -> httpx.Response:
        data = {"nev": credentials.username, "pass": credentials.password}
        if credentials.totp_secret:
            data["2factor"] = one_time_code(credentials.totp_secret)
        return await http.post("/login.php", data=data)

    async def _search_page(self, query: Query, page: int) -> tuple[list[TrackerHit], bool]:
        response = await self._get(
            self.list_page,
            params=[
                ("oldal", str(page)),
                ("miben", "nev" if query.by_name else "imdb"),
                ("mire", query.text),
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
        hits = [self._hit(item) for item in data.get("results") or []]
        has_next = page * int(data.get("perpage") or 1) < int(data.get("total_results") or 0)
        return hits, has_next

    def _hit(self, item: dict[str, Any]) -> TrackerHit:
        category = item.get("category", "")
        return TrackerHit(
            tracker_id=self.id,
            torrent_id=str(item["torrent_id"]),
            download_url=item["download_url"],
            imdb_id=item.get("imdb_id") or None,
            seeders=int(item.get("seeders") or 0),
            hungarian="hun" in category,
            resolution=720 if "hd" in category else 480,
            name=str(item.get("release_name") or ""),
        )

    def _no_results(self, page: str) -> list[TrackerHit]:
        """When there are no results, nCore sends an HTML page instead of JSON."""
        message = LexborHTMLParser(page).css_first(".lista_mini_error")
        if message and message.text(strip=True) == "Nincs találat!":
            return []
        raise Unavailable("Az nCore váratlan választ adott.")

    async def details(self, torrent_id: str) -> str:
        # The NFO usually has the output of MediaInfo; subtitles are often only listed in the description.
        pages = await asyncio.gather(
            *(
                self._get("/ajax.php", params={"action": action, "id": torrent_id})
                for action in ("nfo", "torrent_drop")
            )
        )
        if not all(page.is_success for page in pages):
            raise Unavailable("Az nCore adatlapja most nem érhető el.")
        return "\n".join(page.text for page in pages)

    async def owed_seeds(self) -> dict[str, str | None]:
        content = await self._hit_and_run_list(everything=False)
        return dict.fromkeys(url_parameters(content, _DETAILS, "id")) | _times_left(content)

    async def settled_seeds(self) -> set[str]:
        content = await self._hit_and_run_list(everything=True)
        return {torrent_id for torrent_id, left in _times_left(content).items() if left == _NOTHING_LEFT}

    async def _hit_and_run_list(self, *, everything: bool) -> LexborNode:
        """What still has to be seeded, or everything downloaded lately."""
        page = await self._get_list("/hitnrun.php", params={"showall": "true" if everything else "false"})
        content = page.css_first("#main_tartalom")
        if content is None:
            raise Unavailable("Az nCore hit and run listája nem olvasható.")
        return content


def _times_left(content: LexborNode) -> dict[str, str | None]:
    """By torrent, the way nCore writes it: `27ó 2p`, or a dash if nothing is left."""
    found: dict[str, str | None] = {}
    for row in content.css(".hnr_torrents"):
        ids, left = url_parameters(row, _DETAILS, "id"), row.css_first(".hnr_ttimespent")
        if len(ids) == 1 and left:  # otherwise it is not clear which torrent it belongs to
            found[ids.pop()] = left.text(strip=True) or None
    return found
