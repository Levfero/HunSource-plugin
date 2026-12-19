"""The API of the web interface: who may do what, and what it changes."""

import sqlite3
from pathlib import Path
from typing import Any

import httpx2 as httpx
import pytest

from hunsource.__main__ import main
from hunsource.areas.accounts import Accounts, _passwords
from hunsource.core.db import Database
from tests.swarm import PIECE, Swarm, torrent_file

MOVIE = "tt1234567"
PASSWORD = "hosszú jelszó"


@pytest.fixture(autouse=True)
def quick_passwords(monkeypatch):
    monkeypatch.setattr(_passwords, "_COST", 2**4)


class Browser:
    """A browser with its own cookies, on the same server as `server.client`."""

    def __init__(self, server) -> None:
        self._http = server.client
        self._cookies = httpx.Cookies()

    def __call__(self, method: str, path: str, status: int = 200, body=None) -> Any:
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


@pytest.fixture
def server(run_server):
    with run_server() as server:
        yield server


@pytest.fixture
def admin(server) -> Browser:
    """Anna, who already had an add-on, sets up the server."""
    browser = Browser(server)
    browser("POST", "/session/setup", 204, {"name": "anna", "password": PASSWORD})
    return browser


@pytest.fixture
def bela(server, admin) -> Browser:
    admin("POST", "/users", 201, {"name": "bela", "password": PASSWORD})
    browser = Browser(server)
    browser.log_in("bela")
    return browser


def test_first_start_creates_one_administrator(server):
    browser = Browser(server)
    assert browser("GET", "/session") | {"version": ""} == {"user": None, "needs_setup": True, "version": ""}
    browser("POST", "/session/setup", 400, {"name": "anna", "password": "rövid"})
    browser("POST", "/session/setup", 204, {"name": "anna", "password": PASSWORD})
    assert browser.user is not None
    assert browser.user["is_admin"]
    assert f"/api/{server.api_key}/" in browser.user["addon_url"]  # the installed add-on still works
    stranger = Browser(server)
    assert not stranger("GET", "/session")["needs_setup"]
    stranger("POST", "/session/setup", 400, {"name": "cili", "password": PASSWORD})


def test_logging_in_and_out(server, admin):
    browser = Browser(server)
    browser.log_in("anna", "rossz jelszó", 401)
    browser.log_in("nincs ilyen", PASSWORD, 401)
    assert browser.user is None
    browser.log_in(" anna ")
    assert browser("GET", "/session")["user"]["name"] == "anna"
    browser("DELETE", "/session", 204)
    assert browser.user is None
    assert admin.user is not None  # the other browser stays logged in


def test_guessing_passwords_is_slowed_down(server, admin, monkeypatch):
    browser = Browser(server)
    for _ in range(5):
        browser.log_in("anna", "rossz jelszó", 401)
    browser.log_in("anna", PASSWORD, 401)
    monkeypatch.setattr("hunsource.areas.accounts._passwords._PAUSE_SECONDS", 0)
    browser.log_in("anna")


def test_session_is_stored_and_expires(run_server, monkeypatch):
    with run_server() as server:
        browser = Browser(server)
        browser("POST", "/session/setup", 204, {"name": "anna", "password": PASSWORD})
        (cookie,) = browser._cookies.values()
    with run_server() as server:
        browser._http = server.client
        assert browser.user is not None
        database = sqlite3.connect(server.services.db._engine.url.database)
        assert cookie not in str(database.execute("SELECT * FROM sessions").fetchall())
        with database:
            database.execute("UPDATE sessions SET expires_at = '2020-01-01 00:00:00.000000'")
        database.close()
        assert browser.user is None


def test_errors_are_in_the_language_of_the_pages(server, admin):
    def answer(**headers: str) -> str:
        login = {"name": "anna", "password": "wrong"}
        response = server.client.post("/web/session", json=login, headers={"X-HunSource": "1", **headers})
        return response.json()["detail"]

    assert answer(**{"X-Language": "en"}) == "Wrong user name or password."
    # The language of the browser was not chosen for this program.
    assert answer(**{"Accept-Language": "en"}) == "Hibás felhasználónév vagy jelszó."


def test_cookie_is_protected(server, admin):
    response = server.client.post(
        "/web/session", json={"name": "anna", "password": PASSWORD}, headers={"X-HunSource": "1"}
    )
    cookie = response.headers["set-cookie"].lower()
    assert "httponly" in cookie
    assert "samesite=strict" in cookie
    assert "path=/web" in cookie
    assert response.headers["cache-control"] == "no-store"


def test_other_sites_cannot_change_anything(server, admin):
    server.client.cookies = admin._cookies
    response = server.client.delete("/web/session")
    assert response.status_code == 403
    question = {"Origin": "http://masik.invalid", "Access-Control-Request-Headers": "X-HunSource"}
    for method in ("POST", "PUT", "DELETE"):
        answer = server.client.options(
            "/web/session", headers=question | {"Access-Control-Request-Method": method}
        )
        assert answer.status_code == 400
    assert admin.user is not None


ADMIN_ONLY = [
    ("GET", "/users"),
    ("POST", "/users"),
    ("PUT", "/users/{admin}"),
    ("DELETE", "/users/{admin}"),
    ("PUT", "/users/{admin}/password"),
    ("POST", "/users/{admin}/key"),
    ("GET", "/users/{admin}/preferences"),
    ("PUT", "/users/{admin}/preferences"),
    ("PUT", "/users/{self}"),
    ("DELETE", "/users/{self}"),
    ("GET", "/trackers"),
    ("PUT", "/trackers/ncore"),
    ("DELETE", "/trackers/ncore"),
    ("GET", "/torrents"),
    ("DELETE", "/torrents/abc"),
    ("PUT", "/torrents/abc/kept"),
    ("GET", "/settings"),
    ("PUT", "/settings/retention"),
    ("PUT", "/settings/tmdb"),
    ("GET", "/log"),
    ("GET", "/playbacks"),
    ("PUT", "/settings/limits"),
    ("GET", "/https"),
    ("PUT", "/https"),
    ("PUT", "/https/certificate"),
    ("PUT", "/https/name"),
    ("GET", "/vpn"),
    ("PUT", "/vpn"),
    ("POST", "/vpn/servers"),
    ("DELETE", "/vpn/servers/abc"),
    ("POST", "/vpn/servers/abc/use"),
]
EVERYBODY = [
    ("GET", "/session"),
    ("POST", "/session"),
    ("DELETE", "/session"),
    ("POST", "/session/setup"),
]


LOGGED_IN = [("POST", "/pairing")]


def test_every_address_is_listed_here(server):
    """A new address has to be added to one of the lists, so nobody forgets to protect it."""
    described = server.client.app.openapi()["paths"]
    listed = ADMIN_ONLY + EVERYBODY + LOGGED_IN
    known = {(method, path.replace("{admin}", "{self}")) for method, path in listed}
    for path, methods in described.items():
        for method in methods:
            generic = path.removeprefix("/web").replace("{user_id}", "{self}")
            generic = generic.replace("{tracker_id}", "ncore").replace("{info_hash}", "abc")
            generic = generic.replace("{server_id}", "abc")
            assert (method.upper(), generic) in known


@pytest.mark.parametrize(("method", "path"), ADMIN_ONLY)
def test_only_administrators_manage_the_server(server, admin, bela, method, path):
    address = path.format(admin=admin.user["id"], self=bela.user["id"])
    assert "rendszergazdai" in bela(method, address, 403)["detail"]
    Browser(server)(method, address, 401)


def test_everybody_manages_their_own_account(server, bela):
    own = f"/users/{bela.user['id']}"
    assert bela("GET", f"{own}/preferences")["languages"] == ["hun"]
    old = bela.user["addon_url"]
    assert bela("POST", f"{own}/key")["addon_url"] == bela.user["addon_url"] != old
    assert server.client.get(server.local(old)).status_code == 401
    assert server.client.get(server.local(bela.user["addon_url"])).status_code == 200

    elsewhere = Browser(server)
    elsewhere.log_in("bela")
    bela("PUT", f"{own}/password", 401, {"current": "rossz jelszó", "new": "másik jelszó"})
    bela("PUT", f"{own}/password", 204, {"current": PASSWORD, "new": "másik jelszó"})
    assert bela.user is not None
    assert elsewhere.user is None
    elsewhere.log_in("bela", "másik jelszó")


def test_managing_users(server, admin):
    anna = admin.user["id"]
    cili = admin("POST", "/users", 201, {"name": "cili"})
    assert not cili["can_log_in"]
    Browser(server).log_in("cili", "-", 401)
    admin("POST", "/users", 400, {"name": " cili "})
    admin("PUT", f"/users/{cili['id']}", 400, {"name": "anna", "is_admin": False})

    # There is always somebody who can manage the server; an administrator without a password cannot.
    admin("PUT", f"/users/{cili['id']}", 200, {"name": "Cili", "is_admin": True})
    admin("PUT", f"/users/{anna}", 400, {"name": "anna", "is_admin": False})
    admin("PUT", f"/users/{cili['id']}/password", 204, {"new": PASSWORD})
    admin("DELETE", f"/users/{anna}", 400)
    admin("PUT", f"/users/{anna}", 200, {"name": "anna", "is_admin": False})
    admin("GET", "/users", 403)

    browser = Browser(server)
    browser.log_in("Cili")
    admin("PUT", f"/users/{anna}/preferences", 200, {"min_seeders": 3})
    browser("DELETE", f"/users/{anna}", 204)
    assert admin.user is None
    assert [user["name"] for user in browser("GET", "/users")] == ["Cili"]
    assert server.client.get(f"/api/{server.api_key}/stremio/manifest.json").status_code == 401
    browser("GET", f"/users/{anna}/preferences", 404)


def test_tracker_accounts_change_while_the_server_is_running(server, admin, ncore):
    ncore.add("1", torrent_file("Film.1080p", ["film.mkv"]), imdb_id=MOVIE)
    assert len(server.streams("movie", MOVIE)) == 1
    (state,) = [tracker for tracker in admin("GET", "/trackers") if tracker["username"]]
    assert state == {
        "id": "ncore",
        "name": "nCore",
        "has_two_factor": True,
        "username": "anna",
        "problem": None,
    }
    assert len(admin("GET", "/trackers")) == 7

    admin("PUT", "/trackers/ncore", 401, {"username": "anna", "password": "rossz"})
    admin("PUT", "/trackers/nincs", 404, {"username": "anna", "password": "rossz"})
    admin("DELETE", "/trackers/ncore", 204)
    admin("DELETE", "/trackers/ncore", 404)
    assert "Nincs beállított tracker" in server.streams("movie", "tt7654321")[0]["description"]
    admin("PUT", "/trackers/ncore", 204, {"username": " anna ", "password": ncore.password})
    ncore.add("2", torrent_file("Masik.1080p", ["masik.mkv"]), imdb_id="tt7654321")
    assert server.streams("movie", "tt7654321")[0]["name"] == "1080p"


def test_unreachable_tracker_is_not_saved(server, admin, monkeypatch):
    async def fail(*_: object) -> None:
        raise httpx.ConnectError("https://titok@ncore.pro")

    monkeypatch.setattr("hunsource.areas.discovery.trackers.ncore.Ncore._log_in", fail)
    answer = admin("PUT", "/trackers/ncore", 503, {"username": "bela", "password": "jelszó"})
    assert answer == {"detail": "A(z) nCore most nem érhető el."}
    assert [state["username"] for state in admin("GET", "/trackers") if state["username"]] == ["anna"]


def test_tracker_problem_is_shown_until_it_is_over(server, admin, ncore):
    def problem() -> str | None:
        return next(state["problem"] for state in admin("GET", "/trackers") if state["id"] == "ncore")

    ncore.is_down = True
    server.streams("movie", MOVIE)
    assert "nCore" in (problem() or "")
    ncore.is_down = False
    server.streams("movie", "tt7654321")
    assert problem() is None


def test_torrent_that_must_be_seeded_is_only_deleted_after_a_warning(
    server, admin, ncore, tmp_path, monkeypatch
):
    with Swarm(tmp_path / "seed", "Film.1080p", {"film.mkv": 5 * PIECE}) as swarm:
        ncore.add("100", swarm.torrent, imdb_id=MOVIE)
        path = server.path(server.streams("movie", MOVIE)[0])
        server.client.get(path)
        storage = admin("GET", "/torrents")
        (torrent,) = storage["torrents"]
        assert (torrent["name"], torrent["tracker_id"]) == ("Film.1080p", "ncore")
        assert torrent["size"] == torrent["full_size"] == 5 * PIECE
        assert torrent["watched_at"].endswith("Z")
        assert storage["free_space"] > 0

        address = f"/torrents/{torrent['info_hash']}"
        ncore.owed = ["100"]
        assert "seedelni" in admin("DELETE", address, 409)["detail"]
        ncore.owed = None
        admin("DELETE", address, 409)
        admin("DELETE", f"{address}?confirmed=true", 503)  # it has just been watched
        monkeypatch.setattr("hunsource.areas.engine._engine._KEEP_PEERS_SECONDS", 0)
        admin("DELETE", f"{address}?confirmed=true", 204)
        assert admin("GET", "/torrents")["torrents"] == []
        admin("DELETE", address, 404)


def test_settings_survive_a_restart(run_server, catalogs):
    with run_server() as server:
        browser = Browser(server)
        browser("POST", "/session/setup", 204, {"name": "anna", "password": PASSWORD})
        assert browser("GET", "/settings") == {
            "retention": {"keep_days": 14, "max_storage_gb": None},
            "limits": {"download_mbps": None, "upload_mbps": None, "max_connections": 300},
            "has_tmdb_key": False,
        }
        browser("PUT", "/settings/retention", 422, {"keep_days": 2, "max_storage_gb": None})
        browser("PUT", "/settings/retention", 204, {"keep_days": 30, "max_storage_gb": 500})
        browser("PUT", "/settings/tmdb", 204, {"api_key": "titkos-kulcs"})
    with run_server() as server:
        browser._http = server.client
        settings = browser("GET", "/settings")
        assert settings["retention"] == {"keep_days": 30, "max_storage_gb": 500}
        assert settings["has_tmdb_key"]
        assert server.services.metadata._tmdb._api_key == "titkos-kulcs"
        browser("PUT", "/settings/tmdb", 204, {"api_key": None})
        assert not browser("GET", "/settings")["has_tmdb_key"]


def test_log_shows_what_happened(server, admin, ncore):
    ncore.add("1", b"not a torrent", imdb_id=MOVIE)
    server.streams("movie", MOVIE)
    assert "A torrent kimarad: ncore/1" in admin("GET", "/log")[-1]["text"]


def test_addon_has_the_logo_of_the_interface(server):
    manifest = server.client.get(f"/api/{server.api_key}/stremio/manifest.json").json()
    file = Path(__file__).parents[2] / "web/public" / server.local(manifest["logo"]).removeprefix("/")
    assert file.read_bytes().startswith(b"\x89PNG")


def test_pages_are_served_next_to_the_api(run_server, tmp_path):
    folder = tmp_path / "dist"
    (folder / "assets").mkdir(parents=True)
    (folder / "index.html").write_text("<p>HunSource</p>", encoding="utf-8")
    (folder / "assets/a-123.js").write_text("1", encoding="utf-8")
    with run_server(web_dir=folder) as server:
        page = server.client.get("/")
        assert "HunSource" in page.text
        assert "frame-ancestors 'none'" in page.headers["content-security-policy"]
        assert page.headers["cache-control"] == "no-cache"
        assert "immutable" in server.client.get("/assets/a-123.js").headers["cache-control"]
        assert server.client.get("/web/nincs").status_code == 404
        assert server.client.get("/api/health").json() == {"success": True}
        assert server.client.get("/..%2f..%2fdata/signing.key").status_code == 404
    with run_server(web_dir=tmp_path / "nincs") as server:
        assert "nincs lefordítva" in server.client.get("/").text


@pytest.mark.anyio
async def test_database_of_the_previous_version_is_kept(tmp_path):
    """The one that milestones 1-5 created."""
    path = tmp_path / "hunsource.db"
    old = sqlite3.connect(path)
    old.executescript(
        """
        CREATE TABLE users (id VARCHAR NOT NULL PRIMARY KEY, name VARCHAR NOT NULL UNIQUE,
                            api_key VARCHAR NOT NULL UNIQUE);
        INSERT INTO users VALUES ('1', 'anna', 'kulcs');
        CREATE TABLE watched_torrents (info_hash VARCHAR NOT NULL PRIMARY KEY, tracker_id VARCHAR NOT NULL,
                                       torrent_id VARCHAR NOT NULL, watched_at DATETIME NOT NULL);
        """
    )
    old.close()
    for _ in range(2):
        db = Database(path)
        db.prepare()
        accounts = Accounts(db)
        user = await accounts.by_api_key("kulcs")
        assert (user.name, user.is_admin, user.can_log_in) == ("anna", False, False)
        assert await accounts.needs_setup()
        db.close()


@pytest.mark.anyio
async def test_failed_update_leaves_the_database_as_it_was(tmp_path, monkeypatch):
    path = tmp_path / "hunsource.db"
    old = sqlite3.connect(path)
    old.execute("CREATE TABLE users (id VARCHAR NOT NULL PRIMARY KEY)")
    old.close()
    steps = [["ALTER TABLE users ADD COLUMN name VARCHAR", "ALTER TABLE nincs ADD COLUMN x VARCHAR"]]
    monkeypatch.setattr("hunsource.core.db.MIGRATIONS", steps)
    db = Database(path)
    with pytest.raises(Exception, match="nincs"):
        db.prepare()
    db.close()
    old = sqlite3.connect(path)
    assert [row[1] for row in old.execute("PRAGMA table_info(users)")] == ["id"]
    assert old.execute("PRAGMA user_version").fetchone() == (0,)
    old.close()


def test_unknown_user_takes_the_same_work_as_a_wrong_password(monkeypatch):
    costs: list[int] = []
    monkeypatch.setattr(_passwords, "_digest", lambda _password, _salt, cost: costs.append(cost) or "x")
    assert not _passwords.matches("jelszó", None)
    assert not _passwords.matches("jelszó", f"{_passwords._COST}$so$y")
    assert costs == [_passwords._COST] * 2


def test_lost_password_is_replaced_from_the_command_line(run_server, tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("HUNSOURCE_DATA_DIR", str(tmp_path / "data"))
    monkeypatch.setattr("getpass.getpass", lambda _: "másik jelszó")
    with run_server() as server:
        browser = Browser(server)
        browser("POST", "/session/setup", 204, {"name": "anna", "password": PASSWORD})
        monkeypatch.setattr("sys.argv", ["hunsource", "reset-password", "anna"])
        assert main() == 0  # while the server is running
        assert browser.user is None
        browser.log_in("anna", "másik jelszó")
        monkeypatch.setattr("sys.argv", ["hunsource", "reset-password", "cili"])
        assert main() == 1
    assert "Nincs ilyen felhasználó" in capsys.readouterr().err
