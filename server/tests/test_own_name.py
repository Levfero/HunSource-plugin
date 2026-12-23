"""A free name for the server, which gets a certificate by itself."""

import time
from datetime import timedelta

import httpx2 as httpx
import pytest

from hunsource.adapters import ddns
from tests.authority import SERVICE
from tests.browser import Admin
from tests.fake_acme import TOKEN, FakeAcme

HOST = "filmek.duckdns.org"


@pytest.fixture
def acme(catalogs, authority) -> FakeAcme:
    return FakeAcme(catalogs, authority.ca)


def settled(admin: Admin) -> dict:
    """The state after the background work has finished."""
    deadline = time.monotonic() + 10
    while (state := admin("GET", "/https"))["is_waiting"]:
        assert time.monotonic() < deadline
        time.sleep(0.02)
    return state


def choice(host: str = HOST, token: str = TOKEN, ip: str | None = "192.168.1.50") -> dict:
    return {"host": host, "token": token, "ip": ip}


@pytest.mark.parametrize(
    ("host", "ip", "address"),
    [
        (HOST, "192.168.1.50", {"domains": "filmek", "ip": "192.168.1.50"}),
        (HOST, None, {"domains": "filmek", "ip": ""}),
        ("filmek.myaddr.tools", "192.168.1.50", {"ip": "192.168.1.50"}),
        ("filmek.myaddr.dev", None, {"ip": "self"}),
    ],
)
def test_name_gets_a_certificate(run_server, authority, port, acme, host, ip, address):
    with run_server(https_port=port, public_url=None) as server:
        admin = Admin(server)
        admin("PUT", "/https/name", 204, choice(f" {host.upper()} ", f"{TOKEN}\n", ip))
        assert settled(admin) == {
            "source": "name",
            "port": port,
            "problem": None,
            "is_waiting": False,
            "address": f"https://{host}:{port}",
        }
        assert acme.updates[0] == address
        assert authority.get(port, "/api/health", host).status_code == 200
    with run_server(https_port=port, public_url=None) as server:  # it is kept after a restart
        assert settled(Admin(server))["problem"] is None
        assert authority.get(port, "/api/health", host).status_code == 200
        assert acme.issued == 1
        assert acme.updates[-1] == address


def test_wrong_name_or_key_changes_nothing(run_server, authority, port, acme, catalogs):
    catalogs.answers[SERVICE] = authority.issue()
    with run_server(https_port=port) as server:
        admin = Admin(server)
        admin("PUT", "/https", 204, {"source": "local"})
        admin("PUT", "/https/name", 400, choice(token="rossz"))
        for host in ("example.com", "duckdns.org", "a.b.duckdns.org", "filmek.duckdns.org.invalid", ""):
            admin("PUT", "/https/name", 400, choice(host))
        admin("PUT", "/https/name", 422, choice(ip="nem cím"))
        catalogs.sites["www.duckdns.org"] = lambda _: httpx.Response(502)
        admin("PUT", "/https/name", 503, choice())
        assert admin("GET", "/https")["source"] == "local"
        assert authority.get(port, "/api/health").status_code == 200
        assert acme.updates == []


def test_refused_certificate_is_explained(run_server, authority, port, acme):
    acme.refuses = True
    with run_server(https_port=port) as server:
        admin = Admin(server)
        admin("PUT", "/https/name", 204, choice())
        assert "nem fogadta el" in settled(admin)["problem"]
        acme.refuses = False
        admin("PUT", "/https/name", 204, choice())
        assert settled(admin)["problem"] is None
        assert authority.get(port, "/api/health", HOST).status_code == 200


def test_waiting_can_be_given_up(run_server, port, acme, catalogs, monkeypatch):
    """The record may take minutes to appear, which must not block anything else."""
    monkeypatch.setattr(ddns, "_POLL_SECONDS", 60)
    catalogs.sites["dns.google"] = lambda _: httpx.Response(200, json={"Status": 3})
    with run_server(https_port=port) as server:
        admin = Admin(server)
        admin("PUT", "/https/name", 204, choice())
        assert admin("GET", "/https")["is_waiting"]
        admin("PUT", "/https", 204, {"source": "off"})
        state = admin("GET", "/https")
        assert (state["source"], state["is_waiting"], state["address"]) == ("off", False, None)
        assert acme.issued == 0


def test_unreachable_name_server_is_left_out(run_server, port, acme, catalogs):
    catalogs.sites["dns.google"] = lambda _: httpx.Response(503)
    with run_server(https_port=port) as server:
        admin = Admin(server)
        admin("PUT", "/https/name", 204, choice())
        assert settled(admin)["problem"] is None


def test_certificate_is_renewed_before_it_expires(run_server, port, acme):
    acme.lifetime = timedelta(minutes=20)  # with the hour behind it, less than a third remains
    with run_server(https_port=port) as server:
        admin = Admin(server)
        admin("PUT", "/https/name", 204, choice())
        settled(admin)
    acme.lifetime = timedelta(days=90)
    for _ in range(2):
        with run_server(https_port=port) as server:
            admin = Admin(server)
            deadline = time.monotonic() + 10
            while acme.issued < 2 and time.monotonic() < deadline:
                time.sleep(0.02)
            assert settled(admin)["problem"] is None
    assert acme.issued == 2


def test_another_name_gets_its_own_certificate(run_server, authority, port, acme):
    with run_server(https_port=port) as server:
        admin = Admin(server)
        for host in (HOST, "sorozatok.duckdns.org"):
            admin("PUT", "/https/name", 204, choice(host))
            assert settled(admin)["problem"] is None
            assert authority.get(port, "/api/health", host).status_code == 200
    assert acme.issued == 2


def test_key_is_not_shown_anywhere(run_server, port, acme, caplog):
    with run_server(https_port=port) as server:
        admin = Admin(server)
        admin("PUT", "/https/name", 204, choice())
        settled(admin)
        assert TOKEN not in str(admin("GET", "/https"))
        assert TOKEN not in str(admin("GET", "/log"))
    assert TOKEN not in caplog.text
