"""A browser on the pages of the server."""

from typing import Any

import httpx2 as httpx

PASSWORD = "hosszú jelszó"


class Browser:
    """With its own cookies, on the same server as `server.client`."""

    def __init__(self, server) -> None:
        self._http = server.client
        self._cookies = httpx.Cookies()

    def __call__(self, method: str, path: str, status: int = 200, body: Any = None) -> Any:
        self._http.cookies = self._cookies
        response = self._http.request(method, f"/web{path}", json=body, headers={"X-HunSource": "1"})
        assert response.status_code == status, response.text
        self._cookies = self._http.cookies
        self._http.cookies = httpx.Cookies()
        return response.json() if response.content else None

    def log_in(self, name: str, password: str = PASSWORD, status: int = 204) -> Any:
        return self("POST", "/session", status, {"name": name, "password": password})

    @property
    def user(self) -> Any:
        return self("GET", "/session")["user"]


class Admin(Browser):
    """Anna, who has the first add-on. If nobody manages the server yet, it is going to be her."""

    def __init__(self, server) -> None:
        super().__init__(server)
        if self("GET", "/session")["needs_setup"]:
            self("POST", "/session/setup", 204, {"name": "anna", "password": PASSWORD})
        else:
            self.log_in("anna")
