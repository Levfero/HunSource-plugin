"""The API of the web interface: who may do what, and what it changes."""

import json
import sqlite3
import time
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import httpx2 as httpx
import pytest

from hunsource.__main__ import main
from hunsource.areas.accounts import Accounts, _passwords
from hunsource.areas.retention import Policy
from hunsource.core.db import Database
from hunsource.core.migrations import MIGRATIONS
from hunsource.core.settings import SettingsStore
from tests.browser import PASSWORD, Admin, Browser
from tests.swarm import PIECE, Swarm, torrent_file
from tests.tracker_sites import HT_BROWSER, HT_COOKIE, huntorrent

MOVIE = "tt1234567"


@pytest.fixture(autouse=True)
def quick_passwords(monkeypatch):
    monkeypatch.setattr(_passwords, "_COST", 2**4)


@pytest.fixture
def server(run_server):
    with run_server() as server:
        yield server


@pytest.fixture
def admin(server) -> Browser:
    """Anna, who already had an add-on, sets up the server."""
    return Admin(server)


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
        assert answer.status_code == 405
        assert "access-control-allow-origin" not in answer.headers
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
    ("PUT", "/trackers/ncore/whole"),
    ("PUT", "/trackers/ncore/owed"),
    ("GET", "/torrents"),
    ("POST", "/torrents/cleanup"),
    ("GET", "/torrents/abc"),
    ("DELETE", "/torrents/abc"),
    ("PUT", "/torrents/abc/kept"),
    ("PUT", "/torrents/abc/whole"),
    ("GET", "/settings"),
    ("PUT", "/settings/retention"),
    ("PUT", "/settings/tmdb"),
    ("PUT", "/settings/torbox"),
    ("GET", "/log"),
    ("GET", "/backups"),
    ("POST", "/backups"),
    ("GET", "/backups/abc"),
    ("POST", "/restart"),
    ("POST", "/vpn/test"),
    ("GET", "/playbacks"),
    ("PUT", "/settings/limits"),
    ("PUT", "/settings/connection"),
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


LOGGED_IN = [("POST", "/pairing"), ("GET", "/cards"), ("POST", "/cards/preview"), ("GET", "/tracker-names")]


def test_every_address_is_listed_here(server):
    """A new address has to be added to one of the lists, so nobody forgets to protect it."""
    described = server.client.app.openapi()["paths"]
    listed = ADMIN_ONLY + EVERYBODY + LOGGED_IN
    known = {(method, path.replace("{admin}", "{self}")) for method, path in listed}
    for path, methods in described.items():
        for method in methods:
            generic = path.removeprefix("/web").replace("{user_id}", "{self}")
            generic = generic.replace("{tracker_id}", "ncore").replace("{info_hash}", "abc")
            generic = generic.replace("{server_id}", "abc").replace("{backup}", "abc")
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


def test_administrator_without_a_password_can_be_removed(server, admin):
    """Such a user cannot log in, so the server still has somebody to manage it."""
    for name, method in (("bela", "PUT"), ("cili", "DELETE")):
        user = admin("POST", "/users", 201, {"name": name, "is_admin": True})
        change = {"name": name, "is_admin": False, "max_age": None} if method == "PUT" else None
        admin(method, f"/users/{user['id']}", 200 if change else 204, change)
    me = admin("GET", "/session")["user"]
    change = {"name": me["name"], "is_admin": False, "max_age": None}
    assert "Legalább egy" in admin("PUT", f"/users/{me['id']}", 400, change)["detail"]


def test_managing_users(server, admin):
    anna = admin.user["id"]
    cili = admin("POST", "/users", 201, {"name": "cili"})
    assert not cili["can_log_in"]
    Browser(server).log_in("cili", "-", 401)
    admin("POST", "/users", 400, {"name": " cili "})
    change = {"name": "anna", "is_admin": True, "max_age": None, "max_streams": 3, "max_storage_gb": 5}
    admin("PUT", f"/users/{cili['id']}", 400, change)
    assert admin("GET", "/users")[1] == cili | {"last_active_at": None}  # all or nothing

    # There is always somebody who can manage the server; an administrator without a password cannot.
    admin("PUT", f"/users/{cili['id']}", 200, {"name": "Cili", "is_admin": True, "max_age": None})
    admin("PUT", f"/users/{anna}", 400, {"name": "anna", "is_admin": False, "max_age": None})
    admin("PUT", f"/users/{cili['id']}/password", 204, {"new": PASSWORD})
    admin("DELETE", f"/users/{anna}", 400)
    admin("PUT", f"/users/{anna}", 200, {"name": "anna", "is_admin": False, "max_age": None})
    admin("GET", "/users", 403)

    browser = Browser(server)
    browser.log_in("Cili")
    admin("PUT", f"/users/{anna}/preferences", 200, {"min_seeders": 3})
    browser("DELETE", f"/users/{anna}", 204)
    assert admin.user is None
    assert [user["name"] for user in browser("GET", "/users")] == ["Cili"]
    assert server.client.get(f"/api/{server.api_key}/stremio/manifest.json").status_code == 401
    browser("GET", f"/users/{anna}/preferences", 404)


def test_anybody_can_design_their_own_cards(server, admin):
    admin("POST", "/users", 201, {"name": "bela", "password": PASSWORD})
    bela = Browser(server)
    bela.log_in("bela")
    choices = bela("GET", "/cards")
    assert choices["presets"][0]["id"] == "default"
    assert {"name": "stream.resolution", "meaning": "Felbontás", "example": "2160p"} in choices["fields"]

    card = {"name": "{stream.resolution}", "description": "{stream.nincs}{stream.uLanguages}"}
    draft = {"card": card, "text_language": "en", "languages": ["eng"]}
    shown = bela("POST", "/cards/preview", 200, draft)
    assert shown["examples"][0] == {"name": "2160p", "description": "English"}
    assert shown["unknown"] == ["stream.nincs"]

    card["name"] = "{stream.resolution"
    assert bela("POST", "/cards/preview", 400, draft)["detail"].startswith("Hiba a sablonban")
    assert bela.user
    own = f"/users/{bela.user['id']}/preferences"
    bela("PUT", own, 400, {"card": card})
    assert bela("GET", own)["card"] is None
    good = {"name": "{stream.resolution}", "description": ""}
    bela("PUT", own, 200, {"card": good})
    assert bela("GET", own)["card"] == good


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
        "whole_torrents": False,
        "must_be_whole": False,
        "heeds_owed": True,
        "needs_cookie": False,
        "site": "https://ncore.pro",
    }
    assert len(admin("GET", "/trackers")) == 7

    admin("PUT", "/trackers/ncore", 401, {"username": "anna", "password": "rossz"})
    admin("PUT", "/trackers/nincs", 404, {"username": "anna", "password": "rossz"})
    admin("DELETE", "/trackers/ncore", 204)
    admin("DELETE", "/trackers/ncore", 404)
    assert "Nincs beállított tracker" in server.streams("movie", "tt7654321")[0]["description"]
    admin("PUT", "/trackers/ncore", 204, {"username": " anna ", "password": ncore.password})
    ncore.add("2", torrent_file("Masik.1080p", ["masik.mkv"]), imdb_id="tt7654321")
    assert server.streams("movie", "tt7654321")[0]["name"].splitlines()[0] == "🔵 Full HD"


def test_unreachable_tracker_is_not_saved(server, admin, monkeypatch):
    async def fail(*_: object) -> None:
        raise httpx.ConnectError("https://titok@ncore.pro")

    monkeypatch.setattr("hunsource.areas.discovery.trackers.ncore.Ncore._log_in", fail)
    answer = admin("PUT", "/trackers/ncore", 503, {"username": "bela", "password": "jelszó"})
    assert answer == {"detail": "A(z) nCore most nem érhető el."}
    assert [state["username"] for state in admin("GET", "/trackers") if state["username"]] == ["anna"]


def test_login_with_the_cookie_of_the_browser(run_server, ncore):
    """Where only a person can log in, the server goes on as the browser that the page is open in."""
    site = httpx.MockTransport(huntorrent().handle)
    address, login = "/trackers/huntorrent", {"username": "anna", "cookie": f"Cookie: {HT_COOKIE}"}
    with run_server() as server:
        server.services.discovery._accounts._transport = site
        admin = Browser(server)
        admin("POST", "/session/setup", 204, {"name": "anna", "password": PASSWORD})
        admin("PUT", address, 400, login | {"cookie": "nem süti"})
        assert "add meg az újat" in admin("PUT", address, 401, login)["detail"]  # from another browser
        server.client.headers["User-Agent"] = HT_BROWSER
        admin("PUT", address, 204, login)
        shown = next(state for state in admin("GET", "/trackers") if state["id"] == "huntorrent")
        assert (shown["username"], shown["needs_cookie"]) == ("anna", True)
        assert "abc123" not in str(shown)
        assert admin("PUT", "/trackers/ncore", 400, {"username": "anna"})["detail"] == "Add meg a jelszót is."
        both = {"username": "anna", "password": "jelszó", "cookie": "nem süti"}
        assert "Ez nem süti" in admin("PUT", "/trackers/ncore", 400, both)["detail"]
    with run_server() as server:
        tracker = server.services.discovery._accounts._trackers["huntorrent"]
        assert tracker.credentials.user_agent == HT_BROWSER
        tracker._http._transport = site
        server.call(tracker.log_in)
        tracker._http.cookies.set("uj", "1", domain="huntorrent.org")  # as if the site had sent it
        server.call(tracker.owed_seeds)
    with run_server() as server:
        assert (
            server.services.discovery._accounts._trackers["huntorrent"].credentials.cookie
            == f"{HT_COOKIE}; uj=1"
        )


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
        assert (torrent["name"], torrent["tracker"]) == ("Film.1080p", "nCore")
        assert torrent["page"] == "https://ncore.pro/torrents.php?action=details&id=100"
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


def test_torrent_page_tells_what_is_left(run_server, ncore, tmp_path, monkeypatch):
    monkeypatch.setattr("hunsource.areas.retention._service._ASK_AGAIN_SECONDS", 0)
    files = {"film.mkv": 5 * PIECE, "minta/minta.mkv": 2 * PIECE}
    with run_server() as server, Swarm(tmp_path / "seed", "Film.1080p", files) as swarm:
        admin = Browser(server)
        admin("POST", "/session/setup", 204, {"name": "anna", "password": PASSWORD})
        admin("PUT", "/settings/retention", 204, {"keep_days": 14, "max_storage_gb": None})
        ncore.add("100", swarm.torrent, imdb_id=MOVIE)
        server.client.get(server.path(server.streams("movie", MOVIE)[0]))

        def told(is_owed: bool | None, time_left: str | None) -> Any:
            deadline = time.monotonic() + 5
            while True:
                (torrent,) = admin("GET", "/torrents")["torrents"]
                if (torrent["is_owed"], torrent["time_left"]) == (is_owed, time_left):
                    return torrent
                assert time.monotonic() < deadline, torrent
                time.sleep(0.05)

        times = lambda torrent: [datetime.fromisoformat(torrent[name]) for name in ("watched_at", "due_at")]  # noqa: E731
        watched_at, due_at = times(told(None, None))
        assert due_at - watched_at == timedelta(days=14)
        ncore.settled = ["100"]
        watched_at, due_at = times(told(False, None))
        assert timedelta(days=14) < due_at - watched_at <= timedelta(days=15, hours=1)
        assert (due_at.astimezone().hour, due_at.minute) == (
            4,
            0,
        )  # when it really goes: at the daily cleanup
        ncore.settled = []
        ncore.owed, ncore.time_left = ["100"], {"100": "1 nap 2 óra"}
        owed_until = datetime.fromisoformat(told(True, "1 nap 2 óra")["owed_until"])
        assert abs(owed_until - datetime.now(UTC) - timedelta(days=1, hours=2)) < timedelta(minutes=1)
        ncore.owed = []
        info_hash = told(False, None)["info_hash"]  # it has been on the list, so now it really is free
        admin("PUT", "/settings/retention", 204, {"keep_days": None, "max_storage_gb": None})
        assert told(False, None)["due_at"] is None

        details = admin("GET", f"/torrents/{info_hash}")
        assert [(file["path"], file["done"], file["size"]) for file in details["files"]] == [
            ("Film.1080p/film.mkv", 5 * PIECE, 5 * PIECE),
            ("Film.1080p/minta/minta.mkv", 0, 2 * PIECE),
        ]
        assert (details["pieces_done"], details["pieces"]) == (5, 7)
        assert [tracker["host"] for tracker in details["trackers"]] == ["127.0.0.1"]
        admin("GET", "/torrents/abc", 404)


def test_whole_torrents_are_a_setting_of_the_tracker(run_server, ncore):
    def setting(tracker_id: str) -> tuple[bool, bool]:
        state = next(state for state in admin("GET", "/trackers") if state["id"] == tracker_id)
        return state["whole_torrents"], state["must_be_whole"]

    with run_server() as server:
        admin = Browser(server)
        admin("POST", "/session/setup", 204, {"name": "anna", "password": PASSWORD})
        assert setting("ncore") == (False, False)
        assert setting("majomparade")[1]
        admin("PUT", "/trackers/majomparade/whole", 404, {"is_on": False})  # it has no account
        admin("PUT", "/trackers/ncore/whole", 204, {"is_on": True})
    with run_server() as server:
        admin._http = server.client
        assert setting("ncore") == (True, False)
        assert server.services.discovery.needs_whole_torrent("ncore")
        admin("PUT", "/trackers/ncore", 204, {"username": "anna", "password": ncore.password})
        assert setting("ncore") == (True, False)  # a new password does not change it


def test_settings_survive_a_restart(run_server, catalogs):
    with run_server() as server:
        browser = Browser(server)
        browser("POST", "/session/setup", 204, {"name": "anna", "password": PASSWORD})
        assert browser("GET", "/settings") == {
            "retention": {"keep_days": 0, "max_storage_gb": None, "cleanup_hour": 4},
            "limits": {"download_mbps": None, "upload_mbps": None, "max_connections": 300},
            "connection": {"port": None, "forwards_port": False, "encryption": "allowed", "utp": True},
            "has_tmdb_key": False,
            "has_torbox_key": False,
        }
        browser("PUT", "/settings/retention", 422, {"keep_days": -1, "max_storage_gb": None})
        browser("PUT", "/settings/retention", 204, {"keep_days": None, "max_storage_gb": None})
        assert browser("GET", "/settings")["retention"]["keep_days"] is None
        browser(
            "PUT", "/settings/retention", 204, {"keep_days": 30, "max_storage_gb": 500, "cleanup_hour": 5}
        )
        browser("PUT", "/settings/tmdb", 204, {"api_key": "titkos-kulcs"})
    with run_server() as server:
        browser._http = server.client
        settings = browser("GET", "/settings")
        assert settings["retention"] == {"keep_days": 30, "max_storage_gb": 500, "cleanup_hour": 5}
        assert settings["has_tmdb_key"]
        assert server.services.metadata._tmdb._api_key == "titkos-kulcs"
        browser("PUT", "/settings/tmdb", 204, {"api_key": None})
        assert not browser("GET", "/settings")["has_tmdb_key"]


def test_log_shows_what_happened(server, admin, ncore):
    ncore.add("1", b"not a torrent", imdb_id=MOVIE)
    server.streams("movie", MOVIE)
    assert "A torrent kimarad: ncore/1" in admin("GET", "/log")[-1]["text"]
    assert admin("GET", "/log?search=kimarad&limit=1")[0]["level"] == "WARNING"
    assert admin("GET", "/log?search=nincs%20ilyen") == []
    admin("GET", "/log?limit=100000", 422)


def test_addon_has_the_logo_of_the_interface(server):
    manifest = server.client.get(f"/api/{server.api_key}/stremio/manifest.json").json()
    assert manifest["logo"].endswith("/logo.png")
    file = Path(__file__).parents[2] / "web/public" / server.local(manifest["logo"]).removeprefix("/")
    assert file.read_bytes().startswith(b"\x89PNG")


def test_offered_setup_of_the_catalogue_has_nothing_private():
    """The player page offers it, and everybody can download it."""
    public = Path(__file__).parents[2] / "web/public"
    page = (public.parent / "src/pages/player.tsx").read_text("utf-8")
    assert "${FILES}aiometadata-config-levfero.json" in page
    config = json.loads((public / "aiometadata-config-levfero.json").read_text("utf-8"))["config"]
    assert config["language"] == "hu-HU"
    assert not any(config["apiKeys"].values())
    assert not config["sessionId"]
    assert not config["managerAccounts"]


def test_offered_collections_match_the_setup_of_the_catalogue():
    """A folder stays empty in Nuvio if the setup does not have its catalogue."""
    public = Path(__file__).parents[2] / "web/public"
    guide = "https://levfero.github.io/HunSource-plugin/"
    page = (public.parent / "src/pages/player.tsx").read_text("utf-8")
    assert "${FILES}nuvio-collections-levfero.json" in page
    setup = json.loads((public / "aiometadata-config-levfero.json").read_text("utf-8"))["config"]
    known = {
        name
        for one in setup["catalogs"]
        if one["enabled"]
        for name in (one["id"], f"{one['id']}_{one['type']}")
    }
    collections = json.loads((public / "nuvio-collections-levfero.json").read_text("utf-8"))
    folders = [folder for collection in collections for folder in collection["folders"]]
    assert {source["catalogId"] for folder in folders for source in folder["sources"]} <= known
    for folder in folders:
        assert folder["catalogSources"] == [
            {key: value for key, value in source.items() if key != "provider"} for source in folder["sources"]
        ]
    addresses = [value for folder in folders for value in folder.values() if str(value).startswith(guide)]
    assert addresses
    assert all((public / address.removeprefix(guide)).is_file() for address in addresses)


def test_pages_are_served_next_to_the_api(run_server, tmp_path):
    folder = tmp_path / "dist"
    (folder / "assets").mkdir(parents=True)
    (folder / "index.html").write_text("<p>HunSource</p>", encoding="utf-8")
    (folder / "logo.png").write_bytes(b"\x89PNG\r\n\x1a\nlogo")
    (folder / "assets/a-123.js").write_text("1", encoding="utf-8")
    with run_server(web_dir=folder) as server:
        page = server.client.get("/")
        assert "HunSource" in page.text
        assert "frame-ancestors 'none'" in page.headers["content-security-policy"]
        assert page.headers["cache-control"] == "no-cache"
        assert "immutable" in server.client.get("/assets/a-123.js").headers["cache-control"]
        assert server.client.get("/logo.png").content == b"\x89PNG\r\n\x1a\nlogo"
        assert server.client.get("/icon.png").content == b"\x89PNG\r\n\x1a\nlogo"
        assert server.client.get("/web/nincs").status_code == 404
        assert server.client.get("/api/health").json() == {"success": True}
        assert server.client.get("/..%2f..%2fdata/signing.key").status_code == 404
    with run_server(web_dir=tmp_path / "nincs") as server:
        assert "nincs lefordítva" in server.client.get("/").text


def test_cors_and_private_network_access_only_cover_player_endpoints(run_server, tmp_path):
    folder = tmp_path / "dist"
    folder.mkdir()
    (folder / "index.html").write_text("<p>HunSource</p>", encoding="utf-8")
    (folder / "logo.png").write_bytes(b"\x89PNG\r\n\x1a\nlogo")
    origin = "https://web.nuvio.tv"
    preflight = {
        "Origin": origin,
        "Access-Control-Request-Method": "GET",
        "Access-Control-Request-Headers": "cache-control, range",
        "Access-Control-Request-Private-Network": "true",
    }
    with run_server(web_dir=folder) as server:
        manifest_path = f"/api/{server.api_key}/stremio/manifest.json"
        for path in (
            manifest_path,
            f"/api/{server.api_key}/stream/proba",
            f"/api/{server.api_key}/subtitles/proba/felirat.vtt",
            "/logo.png",
            "/icon.png",
        ):
            asked = server.client.options(path, headers=preflight)
            assert asked.status_code == 200
            assert asked.headers["access-control-allow-origin"] == "*"
            assert asked.headers["access-control-allow-private-network"] == "true"
            assert asked.headers["access-control-allow-headers"] == "cache-control, range"

        for path in (manifest_path, "/logo.png", "/icon.png"):
            fetched = server.client.get(path, headers={"Origin": origin})
            assert fetched.status_code == 200
            assert fetched.headers["access-control-allow-origin"] == "*"

        manifest = server.client.get(manifest_path, headers={"Origin": origin})
        exposed = {h.strip().lower() for h in manifest.headers["access-control-expose-headers"].split(",")}
        assert {"accept-ranges", "content-length", "content-range"} <= exposed

        disallowed = server.client.options(
            manifest_path, headers=preflight | {"Access-Control-Request-Method": "POST"}
        )
        assert disallowed.status_code == 400

        for path in ("/web/session", "/", "/api/health", "/api/auth/pair/status/kod"):
            asked = server.client.options(path, headers=preflight)
            assert "access-control-allow-origin" not in asked.headers
            assert "access-control-allow-private-network" not in asked.headers
            fetched = server.client.get(path, headers={"Origin": origin})
            assert fetched.status_code == 200
            assert "access-control-allow-origin" not in fetched.headers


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
        CREATE TABLE torrent_files (tracker_id VARCHAR NOT NULL, torrent_id VARCHAR NOT NULL, data BLOB);
        CREATE TABLE tracker_accounts (tracker_id VARCHAR NOT NULL PRIMARY KEY, username VARCHAR NOT NULL,
                                       password VARCHAR NOT NULL, totp_secret VARCHAR);
        CREATE TABLE preferences (user_id VARCHAR NOT NULL PRIMARY KEY, value VARCHAR NOT NULL);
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
@pytest.mark.parametrize(
    ("chosen", "expected"),
    [
        (None, Policy(keep_days=14)),
        (Policy(keep_days=30, max_storage_gb=500), Policy(keep_days=30, max_storage_gb=500)),
    ],
)
async def test_update_does_not_shorten_the_stay_of_the_torrents(tmp_path, monkeypatch, chosen, expected):
    """14 days were the default until this step, and only stored once somebody had saved the settings."""
    before = next(
        i for i, step in enumerate(MIGRATIONS) if any("'Policy'" in statement for statement in step)
    )
    path = tmp_path / "hunsource.db"
    db = Database(path)
    db.prepare()
    await Accounts(db).create("anna")
    if chosen:
        await SettingsStore(db).save(chosen)
    db.close()
    old = sqlite3.connect(path)
    old.execute(f"PRAGMA user_version = {before}")
    old.close()
    monkeypatch.setattr("hunsource.core.db.MIGRATIONS", MIGRATIONS[: before + 1])  # the later ones are done
    db = Database(path)
    db.prepare()
    assert await SettingsStore(db).load(Policy) == expected
    db.close()


@pytest.mark.anyio
async def test_update_lets_everybody_go_on_using_the_cloud(tmp_path):
    before = next(i for i, step in enumerate(MIGRATIONS) if "uses_cloud" in step[0])
    path = tmp_path / "hunsource.db"
    db = Database(path)
    db.prepare()
    anna = await Accounts(db).create("anna")
    db.close()
    old = sqlite3.connect(path)
    old.execute("ALTER TABLE users DROP COLUMN uses_cloud")
    old.execute(f"PRAGMA user_version = {before}")
    old.commit()
    old.close()
    db = Database(path)
    db.prepare()
    assert await Accounts(db).get(anna.id) == anna
    assert anna.uses_cloud
    db.close()


@pytest.mark.anyio
async def test_new_server_keeps_torrents_only_while_they_are_owed(tmp_path):
    db = Database(tmp_path / "hunsource.db")
    db.prepare()
    db.close()
    db = Database(tmp_path / "hunsource.db")  # the second start is not an update
    db.prepare()
    assert (await SettingsStore(db).load(Policy)).keep_days == 0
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
