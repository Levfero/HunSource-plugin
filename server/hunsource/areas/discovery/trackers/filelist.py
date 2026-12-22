"""FileList. Knowledge of the site comes from StremHU Source (GPL-3.0)."""

import re
import unicodedata

import httpx2 as httpx
from selectolax.lexbor import LexborHTMLParser, LexborNode

from hunsource.areas.discovery._model import Credentials, Query, TrackerHit
from hunsource.areas.discovery.trackers._pages import (
    attribute,
    find_imdb_id,
    link_text,
    number,
    url_parameter,
)
from hunsource.areas.discovery.trackers.base import Tracker
from hunsource.core.errors import Unavailable

_DETAILS = 'a[href*="details.php?id="]'

# The searched categories, and the resolution they suggest if the name has none.
_RESOLUTIONS = {
    # movies: SD, DVD, DVD-RO, HD, 4K, HD-RO, Blu-Ray, 3D, 4K Blu-Ray
    **{"1": 480, "2": 480, "3": 480, "4": 720, "6": 2160, "19": 720, "20": 1080, "25": 1080, "26": 2160},
    # series: TV, cartoons, HD, SD, anime, 4K, Romanian dub, K-drama
    **{"14": 480, "15": 480, "21": 720, "23": 480, "24": 720, "27": 2160, "28": None, "31": 720},
}

# The list of downloads describes the seeding state in words, in English or Romanian.
_OWED = re.compile(
    r"\bhnr\b|h\s*&\s*r|hit\s*(?:and|&)\s*run"
    r"|needs?\s+(?:seed|seeding|ratio|time)|(?:seed|seeding|ratio|time)\s+(?:needed|required|missing|left)"
    r"|not\s+(?:completed|cleared|ok|seeded|satisfied|fulfilled)"
    r"|\b(?:incomplete|unsatisfied|unfulfilled|warning|danger|pending)\b"
    r"|\b(?:nefinalizat|neterminat|nesatisfacut|neindeplinit|avertizare|risc|restant)\b"
    r"|(?:necesita|trebuie).*(?:seed|ratio|ratie|timp)"
)
_SETTLED = re.compile(
    r"\b(?:complete|completed|cleared|ok|safe|done|satisfied|fulfilled|seeded)\b"
    r"|\b(?:finalizat|completat|indeplinit|satisfacut)\b"
)
_EMPTY = re.compile(
    r"\bno\s+(?:torrents|results|snatches|records)\b|\bnothing\s+found\b|\bempty\b"
    r"|\bnu\s+(?:exista|sunt)\s+(?:torrente|rezultate|inregistrari)\b"
)


class FileList(Tracker):
    id = "filelist"
    name = "FileList"
    base_url = "https://filelist.io"
    page = "/details.php?id={id}"
    searches_names = False
    is_hungarian = False

    async def _log_in(self, http: httpx.AsyncClient, credentials: Credentials) -> httpx.Response:
        page = LexborHTMLParser((await http.get("/login.php", params={"returnto": "/"})).text)
        fields = {
            field.attributes.get("name") or "": field.attributes.get("value") or ""
            for field in page.css("form input[name]")
        }
        if "validator" not in fields:
            raise Unavailable("A FileList bejelentkező oldala megváltozott.")
        fields |= {"username": credentials.username, "password": credentials.password, "unlock": "1"}
        return await http.post("/takelogin.php", data=fields)

    async def _search_page(self, query: Query, page: int) -> tuple[list[TrackerHit], bool]:
        params = {
            "search": query.text.removeprefix("tt"),
            "searchin": "3",  # IMDb identifier
            "sort": "5",  # peers
            "incldead": "0",
            "page": str(page - 1),
            **{f"cats[{index}]": category for index, category in enumerate(_RESOLUTIONS)},
        }
        content = LexborHTMLParser((await self._get("/browse.php", params=params)).text)
        hits = self._read_rows(content.css(".torrentrow"), lambda row: self._read_row(row, query.text))
        has_next = any(
            httpx.URL(link.attributes.get("href") or "").params.get("page") == str(page)
            for link in content.css('a[href*="page="]')
        )
        return hits, has_next

    def _read_row(self, row: LexborNode, searched: str) -> TrackerHit | None:
        category = url_parameter(attribute(row, 'a[href*="browse.php?cat="]'), "cat")
        cells = row.css("td, .torrenttable")
        if category not in _RESOLUTIONS or len(cells) < 9:
            return None
        return TrackerHit(
            tracker_id=self.id,
            torrent_id=url_parameter(attribute(row, _DETAILS), "id"),
            download_url=self._absolute(attribute(row, 'a[href*="download.php?id="]')),
            # Not every row has a link, but the search was made by identifier.
            imdb_id=find_imdb_id(row) or searched,
            seeders=number(cells[8]),
            hungarian=False,
            resolution=_RESOLUTIONS[category],
            name=link_text(row, _DETAILS),
        )

    async def owed_seeds(self) -> dict[str, str | None]:
        page = await self._get_list("/snatchlist.php")
        rows = [row for row in page.css("tr") if row.css_first(_DETAILS)]
        if not rows:
            if page.body and _EMPTY.search(_plain(page.body.text())):
                return {}
            raise Unavailable("A FileList letöltési listája nem olvasható.")
        owed: set[str] = set()
        for row in rows:
            state = _seeding_state(row)
            if _OWED.search(state):
                owed.add(url_parameter(attribute(row, _DETAILS), "id"))
            elif not _SETTLED.search(state):
                raise Unavailable("A FileList letöltési listáján ismeretlen állapot van.")
        return dict.fromkeys(owed)


def _seeding_state(row: LexborNode) -> str:
    """Everything in the row that may describe the seeding state, without the torrent's name."""
    copy = LexborHTMLParser(f"<table>{row.html}</table>")
    for link in copy.css(_DETAILS):
        link.decompose()
    words = [copy.body.text(separator=" ") if copy.body else ""]
    for node in copy.css("[title], [alt], [aria-label], [class]"):
        words += [node.attributes.get(name) or "" for name in ("title", "alt", "aria-label", "class")]
    return _plain(" ".join(words))


def _plain(text: str) -> str:
    """Lower case, without accents, with single spaces."""
    letters = [letter for letter in unicodedata.normalize("NFD", text) if not unicodedata.combining(letter)]
    return re.sub(r"[\s_-]+", " ", "".join(letters).lower())
