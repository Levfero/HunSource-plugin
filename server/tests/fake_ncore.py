"""Stands in for nCore: imitates its session, search and downloads, without a network."""

import httpx2 as httpx

from hunsource.areas.discovery._titles import plain
from hunsource.areas.engine import read_torrent


class FakeNcore:
    def __init__(self) -> None:
        self.password = "jelszo"
        self.torrents: dict[str, dict[str, object]] = {}
        self.files: dict[str, bytes] = {}
        self.logins = 0
        self.login_attempts = 0
        self.searches = 0
        self.names: list[str] = []  # what was searched for by name
        self.downloads: list[str] = []  # the .torrent files that were asked for
        self.owed: list[str] | None = []  # the hit and run list; None: an unrecognisable page
        self.owed_requests = 0
        self.time_left: dict[str, str] = {}  # how long something still has to be seeded
        self.settled: list[str] = []  # no longer has to be seeded; only on the full list
        self.is_down = False
        self.details: dict[str, str] = {}
        self.details_requests = 0
        self._session: str | None = None

    def add(
        self, torrent_id: str, data: bytes, *, imdb_id: str | None, seeders: int = 5, category: str = "hd"
    ) -> None:
        self.files[torrent_id] = data
        self.torrents[torrent_id] = {
            "torrent_id": torrent_id,
            "download_url": f"https://ncore.pro/torrents.php?action=download&id={torrent_id}",
            "imdb_id": imdb_id,
            "seeders": str(seeders),
            "category": category,
            "release_name": _name(data),
        }

    def expire_session(self) -> None:
        self._session = None

    @property
    def transport(self) -> httpx.MockTransport:
        return httpx.MockTransport(self.handle)

    def handle(self, request: httpx.Request) -> httpx.Response:
        if self.is_down:
            return httpx.Response(200, text="<html>Karbantartás</html>")
        if request.url.path == "/login.php":
            self.login_attempts += request.method == "POST"
            if request.method == "POST" and f"pass={self.password}".encode() in request.content:
                self.logins += 1
                self._session = f"s{self.logins}"
                cookie = f"session={self._session}; Path=/"
                return httpx.Response(302, headers={"Location": "/index.php", "Set-Cookie": cookie})
            if request.method == "POST":
                return httpx.Response(302, headers={"Location": "/login.php?problema=1"})
            return httpx.Response(200, text="<html>Belépés</html>")
        if self._session is None or f"session={self._session}" not in request.headers.get("cookie", ""):
            return httpx.Response(302, headers={"Location": "/login.php"})
        if request.url.path == "/ajax.php":
            self.details_requests += 1
            text = self.details.get(request.url.params["id"])
            is_nfo = request.url.params["action"] == "nfo"
            return httpx.Response(404) if text is None else httpx.Response(200, text=text if is_nfo else "")
        if request.url.path == "/hitnrun.php":
            everything = request.url.params["showall"] == "true"
            self.owed_requests += not everything
            if self.owed is None:
                return httpx.Response(200, text="<html>Karbantartás</html>")
            rows = [self._owed_row(item, self.time_left.get(item)) for item in self.owed]
            if everything:
                rows += [self._owed_row(item, "-") for item in self.settled]
            return httpx.Response(200, text=f'<div id="main_tartalom">{"".join(rows)}</div>')
        if request.url.path != "/torrents.php":
            return httpx.Response(200, text="<html>Kezdőlap</html>")
        params = request.url.params
        if params.get("action") == "download":
            self.downloads.append(params["id"])
            return httpx.Response(200, content=self.files[params["id"]])
        self.searches += 1
        if params["miben"] == "nev":
            self.names.append(params["mire"])
        found = [item for item in self.torrents.values() if self._fits(item, params["miben"], params["mire"])]
        if not found:
            return httpx.Response(200, text='<div class="lista_mini_error">Nincs találat!</div>')
        return httpx.Response(200, json={"results": found, "total_results": len(found), "perpage": 50})

    def _owed_row(self, item: str, time_left: str | None) -> str:
        cell = (
            f'<div class="hnr_ttimespent"><span class="stopped">{time_left}</span></div>' if time_left else ""
        )
        name = f'<div class="hnr_tname"><a href="torrents.php?action=details&amp;id={item}">Film</a></div>'
        return f'<div class="hnr_all"><div class="hnr_torrents">{name}{cell}</div></div>'

    def _fits(self, item: dict[str, object], kind: str, text: str) -> bool:
        if kind == "imdb":
            return item["imdb_id"] == text
        name = plain(str(item["release_name"]))
        return all(word in name for word in text.split())


def _name(data: bytes) -> str:
    try:
        return read_torrent(data).name
    except Exception:  # some tests are about files that are not torrents
        return ""
