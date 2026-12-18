"""Az nCore helyettesítője: munkamenetet, keresést és letöltést utánoz, hálózat nélkül."""

import httpx2 as httpx


class FakeNcore:
    def __init__(self) -> None:
        self.password = "jelszo"
        self.torrents: dict[str, dict[str, object]] = {}
        self.files: dict[str, bytes] = {}
        self.logins = 0
        self.login_attempts = 0
        self.searches = 0
        self.owed: list[str] | None = []  # a hit and run lista; None: felismerhetetlen oldal
        self.owed_requests = 0
        self._session: str | None = None

    def add(
        self, torrent_id: str, data: bytes, *, imdb_id: str, seeders: int = 5, category: str = "hd"
    ) -> None:
        self.files[torrent_id] = data
        self.torrents[torrent_id] = {
            "torrent_id": torrent_id,
            "download_url": f"https://ncore.pro/torrents.php?action=download&id={torrent_id}",
            "imdb_id": imdb_id,
            "seeders": str(seeders),
            "category": category,
        }

    def expire_session(self) -> None:
        self._session = None

    @property
    def transport(self) -> httpx.MockTransport:
        return httpx.MockTransport(self._handle)

    def _handle(self, request: httpx.Request) -> httpx.Response:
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
        if request.url.path == "/hitnrun.php":
            self.owed_requests += 1
            if self.owed is None:
                return httpx.Response(200, text="<html>Karbantartás</html>")
            links = [f'<a href="torrents.php?action=details&amp;id={item}">Film</a>' for item in self.owed]
            return httpx.Response(200, text=f'<div id="main_tartalom">{"".join(links)}</div>')
        if request.url.path != "/torrents.php":
            return httpx.Response(200, text="<html>Kezdőlap</html>")
        params = request.url.params
        if params.get("action") == "download":
            return httpx.Response(200, content=self.files[params["id"]])
        self.searches += 1
        found = [item for item in self.torrents.values() if item["imdb_id"] == params["mire"]]
        if not found:
            return httpx.Response(200, text='<div class="lista_mini_error">Nincs találat!</div>')
        return httpx.Response(200, json={"results": found, "total_results": len(found), "perpage": 50})
