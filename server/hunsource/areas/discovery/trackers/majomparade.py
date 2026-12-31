"""Majomparádé. Knowledge of the site comes from StremHU Source (author: Sappi, GPL-3.0)."""

import httpx2 as httpx
from selectolax.lexbor import LexborNode

from hunsource.areas.discovery._model import Query, TrackerHit
from hunsource.areas.discovery.trackers._pages import (
    attribute,
    find_imdb_id,
    link_text,
    number,
    path_part,
    url_parameter,
)
from hunsource.areas.discovery.trackers.base import Tracker
from hunsource.core.errors import Unavailable

# Identifiers in the category links; movies first, then series.
_HUNGARIAN = {"6", "14", "12", "18", "19"}
_HD = {"12", "11", "19", "20"}


class Majomparade(Tracker):
    id = "majomparade"
    name = "Majomparádé"
    base_url = "https://majomparade.eu"
    page = "/torrent/{id}"
    login_page = "/login"
    login_action = "/login/do"
    list_page = "/torrents/"
    needs_whole_torrent = True

    def _is_logged_out(self, response: httpx.Response) -> bool:
        if response.url.path != self.login_action:
            return response.url.path.startswith(self.login_page)
        try:  # the login answers with JSON
            return response.json().get("success") is False
        except ValueError:
            return True

    async def _search_page(self, query: Query, page: int) -> tuple[list[TrackerHit], bool]:
        params = {
            "action": "search",
            "search_text": query.text,
            "sort": "5",
            "order_by": "0",
            "page": str(page - 1),
        }
        content = await self._get_page(self.list_page, params=params)
        hits = self._read_rows(content.css("article.torrent-card"), self._read_card)
        pagination = content.css_first(".pagination")
        links = [node for node in pagination.iter() if node.tag in ("a", "span", "li")] if pagination else []
        # The last link leads to the next page; it is disabled on the last one.
        return hits, bool(links) and "disabled" not in (links[-1].attributes.get("class") or "")

    def _read_card(self, card: LexborNode) -> TrackerHit:
        category = url_parameter(attribute(card, 'a[href*="categories[]="]'), "categories[]")
        download = attribute(card, 'a[href*="/download/"]')
        stats = card.css(".torrent-card__side .t-stats a")
        return TrackerHit(
            tracker_id=self.id,
            torrent_id=path_part(download, "/download/"),
            download_url=self._absolute(download),
            imdb_id=find_imdb_id(card),
            seeders=number(stats[1]) if len(stats) > 1 else 0,
            hungarian=category in _HUNGARIAN,
            resolution=720 if category in _HD else 480,
            name=link_text(card, 'a[href*="/torrent/"]'),
        )

    async def owed_seeds(self) -> dict[str, str | None]:
        content = (await self._get_list("/hnr")).css_first("#main-section")
        if content is None:
            raise Unavailable("A Majomparádé hit and run listája nem olvasható.")
        links = content.css('table a[href*="/torrent/"]')
        return dict.fromkeys(path_part(link.attributes.get("href") or "", "/torrent/") for link in links)
