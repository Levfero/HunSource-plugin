"""IPTorrents. Knowledge of the site comes from StremHU Source (GPL-3.0)."""

import re

import httpx2 as httpx
from selectolax.lexbor import LexborHTMLParser, LexborNode

from hunsource.areas.discovery._model import Credentials, Query, TrackerHit
from hunsource.areas.discovery.trackers._pages import attribute, number, path_part
from hunsource.areas.discovery.trackers.base import Tracker

# Movies, then series; sent as names without a value.
_CATEGORY_IDS = [
    *("72", "87", "77", "101", "89", "90", "96", "6", "48", "54", "62", "38", "68", "20", "100", "7"),
    *("73", "26", "55", "78", "23", "24", "25", "66", "82", "65", "83", "79", "22", "5", "99", "4"),
]
_VIDEO_CATEGORY = re.compile(r"(?:4K|Movies?|TV|Documentaries|Sports)\b")
# What the category says about the resolution if the name does not; the first match wins.
_RESOLUTIONS = [
    (re.compile(r"4K"), 2160),
    (re.compile(r"480p|DVD|Xvid|MP4|Kids|SD|Mobile"), 480),
    (re.compile(r"Blu-?ray|BD|Web-DL|x265|3D", re.IGNORECASE), 1080),
    (re.compile(r"x264"), 720),
]
_MAX_HITS = 20


class IpTorrents(Tracker):
    id = "iptorrents"
    name = "IPTorrents"
    base_url = "https://iptorrents.com"
    page = "/t/{id}"
    # Strict limits: more requests at once are refused, so searches by name are left out too.
    max_parallel = 1
    searches_names = False
    is_hungarian = False

    async def _log_in(self, http: httpx.AsyncClient, credentials: Credentials) -> httpx.Response:
        data = {"username": credentials.username, "password": credentials.password}
        return await http.post("/do-login.php", data=data)

    def _is_logged_out(self, response: httpx.Response) -> bool:
        return response.url.path in ("/login.php", "/do-login.php")

    async def _search_page(self, query: Query, page: int) -> tuple[list[TrackerHit], bool]:  # noqa: ARG002
        # Some torrents only have the number of the identifier in their description.
        for text in (query.text, query.text.removeprefix("tt")):
            params = {"q": text, "qf": "all", "o": "seeders", **dict.fromkeys(_CATEGORY_IDS, "")}
            content = LexborHTMLParser((await self._get("/t", params=params)).text)
            rows = content.css("table#torrents tbody tr")
            if hits := self._read_rows(rows, lambda row: self._read_row(row, query.text)):
                # Only the best results, without further pages, because of the strict limits.
                return sorted(hits, key=lambda hit: hit.seeders, reverse=True)[:_MAX_HITS], False
        return [], False

    def _read_row(self, row: LexborNode, imdb_id: str) -> TrackerHit | None:
        icon = row.css_first("td.i img")
        if icon is None:
            return None
        file_name = (icon.attributes.get("src") or "").rpartition("/")[2]
        category = (icon.attributes.get("alt") or "").strip() or file_name.rpartition(".")[0]
        if not _VIDEO_CATEGORY.match(category):
            return None
        download = attribute(row, 'a[href*="download.php/"]')
        return TrackerHit(
            tracker_id=self.id,
            torrent_id=path_part(attribute(row, 'td.al a[href^="/t/"]'), "/t/"),
            download_url=self._absolute(download if "://" in download else "/" + download.lstrip("/")),
            imdb_id=imdb_id,  # the list does not show it
            seeders=number(row.css("td")[-2]),
            hungarian=False,
            resolution=next((value for pattern, value in _RESOLUTIONS if pattern.search(category)), None),
        )

    async def owed_seeds(self) -> dict[str, str | None]:
        """Torrents with neither a 1:1 ratio nor 336 hours of seeding yet."""
        page = await self._get_list("/seeding_required.php")
        ids = {(row.attributes.get("id") or "").removeprefix("line") for row in page.css('tr[id^="line"]')}
        return dict.fromkeys(torrent_id for torrent_id in ids if torrent_id.isdigit())
