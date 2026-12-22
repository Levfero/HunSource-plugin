"""The torrents go through the tunnel, or nowhere. The tunnel is a stand-in, the torrents are real."""

import base64
import gc
import sys
import time
from collections.abc import Callable
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from typing import Any

import pytest

from hunsource.areas.engine import Connection, Direct, Proxy
from hunsource.areas.engine._settings import network_settings
from hunsource.areas.vpn._config import parse, render
from hunsource.core.errors import InvalidRequest, NotFound, Unavailable
from tests.fake_wireproxy import FAR_END
from tests.swarm import PIECE, Swarm, listen_address

MOVIE = "tt1234567"
HERE = "127.0.0.1"
KEY = base64.b64encode(bytes(range(32))).decode()
PUBLIC_KEY = base64.b64encode(bytes(32)).decode()


def config(server: str = "budapest") -> str:
    return f"""
[Interface]
# Key for test
PrivateKey = {KEY}
Address = 10.2.0.2/32
DNS = 10.2.0.1

[Peer]
PublicKey = {PUBLIC_KEY}
AllowedIPs = 0.0.0.0/0, ::/0
Endpoint = {server}:51820
"""


@pytest.fixture(autouse=True)
def hurry(monkeypatch):
    monkeypatch.setattr("hunsource.areas.vpn._service._CHECK_SECONDS", 0.05)
    monkeypatch.setattr("hunsource.areas.vpn._service._LOST_AFTER_SECONDS", 0.4)
    monkeypatch.setattr("hunsource.areas.vpn._service._SWITCH_AFTER_SECONDS", 1.0)
    monkeypatch.setattr("hunsource.areas.vpn._service._MAX_PAUSE_SECONDS", 0.1)


@pytest.fixture
def movie(tmp_path, ncore):
    with Swarm(tmp_path / "seed", "Film.2024.1080p", {"film.mkv": 30 * PIECE}) as swarm:
        ncore.add("1", swarm.torrent, imdb_id=MOVIE)
        yield swarm


class Exit:
    """What the far end of the tunnel has seen."""

    def __init__(self, folder: Path) -> None:
        self._folder = folder
        self.command = (sys.executable, str(Path(__file__).with_name("fake_wireproxy.py")), str(folder))

    def _lines(self, name: str) -> list[str]:
        file = self._folder / name
        return file.read_text(encoding="utf-8").splitlines() if file.exists() else []

    @property
    def servers(self) -> list[str]:
        return self._lines("servers.txt")


@pytest.fixture
def far_end(tmp_path) -> Exit:
    return Exit(tmp_path)


@pytest.fixture
def run(run_server, far_end):
    return lambda: run_server(wireproxy=far_end.command)


def wait_until(condition: Callable[[], object]) -> None:
    deadline = time.monotonic() + 15
    while not condition():
        assert time.monotonic() < deadline
        time.sleep(0.02)


def turn_on(server, *servers: str, wait: bool = True) -> None:
    vpn = server.services.vpn
    for name in servers:
        server.call(vpn.add_server, name, config(name))
    server.call(vpn.turn_on)
    if wait:
        wait_until(lambda: vpn.state.connected_since)


def watch(server, first: int = 0, last: int = 30 * PIECE - 1) -> bytes:
    path = server.path(server.streams("movie", MOVIE)[0])
    return server.client.get(path, headers={"Range": f"bytes={first}-{last}"}).content


def assert_tunnelled(swarm: Swarm, visits: int = 0, peers: int = 0) -> None:
    """Everything after the first so many calls and connections came out of the tunnel."""
    assert {address for _, address in swarm.visits[visits:]} <= {FAR_END}
    assert set(swarm.peers[peers:]) <= {FAR_END}


def test_everything_goes_through_the_tunnel(run, movie):
    with run() as server:
        turn_on(server, "budapest")
        assert watch(server) == movie.contents["film.mkv"]
        assert movie.visits
        assert movie.peers
    assert movie.client_events[-1] == "stopped"  # signs off before the tunnel is closed
    assert_tunnelled(movie)


def test_tunnel_stays_on_after_a_restart(run, movie):
    with run() as server:
        turn_on(server, "budapest")
        watch(server, 0, PIECE)
    with run() as server:
        wait_until(lambda: server.services.vpn.state.connected_since)
        # A torrent that does not want anything more introduces itself like this.
        wait_until(lambda: movie.client_events[2:] == ["paused"])
    assert_tunnelled(movie)


def test_nothing_moves_while_the_server_is_silent(run, movie, monkeypatch):
    monkeypatch.setattr("hunsource.areas.engine._engine._RECONNECT_SECONDS", 0.5)
    monkeypatch.setattr("hunsource.areas.engine._engine._PIECE_SECONDS", 0.5)
    with run() as server:
        turn_on(server, "silent", wait=False)
        wait_until(lambda: server.services.vpn.state.problem)
        assert "silent" in server.services.vpn.state.problem
        notice = server.streams("movie", MOVIE)[-1]
        assert "VPN" in notice["description"]
        with pytest.raises(RuntimeError):  # the response ends halfway
            watch(server)
    assert (movie.uploaded, movie.visits, movie.peers) == (0, [], [])


def test_running_torrents_move_over_and_back(run, movie):
    content = movie.contents["film.mkv"]
    with run() as server:
        watch(server, 0, PIECE)
        assert set(movie.peers) == {HERE}

        turn_on(server, "budapest")
        events = [event for event, _ in movie.visits]
        signed_off = events.index("stopped") + 1  # the last thing that may happen directly
        direct = len(movie.peers)
        assert watch(server, 4 * PIECE, 6 * PIECE) == content[4 * PIECE : 6 * PIECE + 1]
        assert len(movie.peers) > direct
        assert_tunnelled(movie, signed_off, direct)

        server.call(server.services.vpn.turn_off)
        before = len(movie.peers)
        assert watch(server, 9 * PIECE, 11 * PIECE) == content[9 * PIECE : 11 * PIECE + 1]
        assert set(movie.peers[before:]) == {HERE}


def test_next_server_takes_over_and_is_remembered(run, movie, far_end):
    with run() as server:
        turn_on(server, "silent", "budapest")
        assert far_end.servers[-1] == "budapest"
        assert watch(server, 0, 9) == movie.contents["film.mkv"][:10]
    assert_tunnelled(movie)
    with run() as server:
        wait_until(lambda: server.services.vpn.state.connected_since)
        assert far_end.servers.count("silent") == 1


def test_stopping_program_is_started_again_then_replaced(run, far_end):
    with run() as server:
        turn_on(server, "broken", wait=False)
        wait_until(lambda: len(far_end.servers) >= 4)
        assert server.services.vpn.blocks_traffic
        server.call(server.services.vpn.add_server, "budapest", config())
        wait_until(lambda: server.services.vpn.state.connected_since)


def test_missing_program_is_a_problem_not_a_direct_connection(run_server, movie, monkeypatch):
    monkeypatch.setattr("hunsource.areas.engine._engine._RECONNECT_SECONDS", 0.3)
    monkeypatch.setattr("hunsource.areas.engine._engine._PIECE_SECONDS", 0.3)
    with run_server(wireproxy=("nincs-ilyen-program",)) as server:
        turn_on(server, "budapest", wait=False)
        wait_until(lambda: "wireproxy" in (server.services.vpn.state.problem or ""))
        with pytest.raises(RuntimeError):  # the response ends halfway
            watch(server)
        assert movie.uploaded == 0


def test_unreadable_settings_block_the_torrents(run, movie, monkeypatch):
    with run() as server:
        watch(server, 0, 9)

        def damage(session) -> None:
            session.connection().exec_driver_sql(
                "INSERT INTO settings (name, value) VALUES ('VpnSettings', '{\"is_on\": 5}')"
            )

        server.call(server.services.db.run, damage)
    visits = len(movie.visits)
    with run() as server:
        wait_until(lambda: server.services.vpn.state.problem)
        assert server.services.vpn.blocks_traffic
        time.sleep(0.5)
        assert len(movie.visits) == visits
        server.call(server.services.vpn.add_server, "budapest", config())  # this repairs it
        wait_until(lambda: len(movie.visits) > visits)


def test_managing_servers(run, far_end):
    with run() as server:
        vpn = server.services.vpn
        with pytest.raises(InvalidRequest, match="Előbb"):
            server.call(vpn.turn_on)
        turn_on(server, "budapest", "vienna")
        budapest, vienna = vpn.state.servers
        assert (budapest.is_active, vienna.is_active, vienna.endpoint) == (True, False, "vienna:51820")
        server.call(vpn.use_server, vienna.id)
        wait_until(lambda: vpn.state.connected_since)
        assert far_end.servers == ["budapest", "vienna"]
        server.call(vpn.remove_server, vienna.id)
        wait_until(lambda: vpn.state.connected_since)
        assert far_end.servers[-1] == "budapest"
        with pytest.raises(InvalidRequest, match="utolsó"):
            server.call(vpn.remove_server, budapest.id)
        server.call(vpn.turn_off)
        server.call(vpn.remove_server, budapest.id)
        with pytest.raises(NotFound):
            server.call(vpn.use_server, budapest.id)


def test_secrets_stay_out_of_the_log(run, caplog):
    caplog.set_level("INFO")
    with run() as server:
        turn_on(server, "budapest")
        assert KEY not in repr(server.services.vpn._saved)
        assert KEY not in repr(parse(config()))
        assert server.services.vpn._entrance.password not in repr(server.services.vpn._entrance)
    assert "wireproxy: ***" in caplog.text
    assert KEY not in caplog.text


def test_configuration_for_the_tunnel():
    text = config().replace("[Peer]", f"PostUp = rm -rf /\nMTU = 1380\n[Peer]\nPresharedKey = {KEY}")
    rendered = render(parse(text), Proxy(1234, "név", "jelszó")).splitlines()
    assert "PostUp" not in "".join(rendered)
    for line in (
        "Address = 10.2.0.2/32",
        "DNS = 10.2.0.1",
        "MTU = 1380",
        "CheckAlive = 10.2.0.1",
        f"PresharedKey = {KEY}",
        "Endpoint = budapest:51820",
        "AllowedIPs = 0.0.0.0/0, ::/0",
        "BindAddress = 127.0.0.1:1234",
    ):
        assert line in rendered


def test_values_in_several_lines_add_up():
    text = (
        config()
        .replace("Address = 10.2.0.2/32", "Address = 10.2.0.2/32\nAddress = fd00::2/128")
        .replace("DNS = 10.2.0.1", "DNS = 10.2.0.1, otthon.example\nDNS = fd00::1")
        .replace("AllowedIPs = 0.0.0.0/0, ::/0", "AllowedIPs = 0.0.0.0/0\nAllowedIPs = ::/0")
    )
    found = parse(text)
    assert found.addresses == ("10.2.0.2/32", "fd00::2/128")
    assert found.dns == ("10.2.0.1", "fd00::1")  # without the domain to search in
    assert found.allowed_ips == ("0.0.0.0/0", "::/0")


def test_names_are_never_resolved_outside_of_the_tunnel():
    assert "DNS = 1.1.1.1" in render(parse(config().replace("DNS = 10.2.0.1", "")), Proxy(1, "a", "b"))


@pytest.mark.parametrize(
    ("old", "new", "named"),
    [
        (KEY, "rövid", "PrivateKey"),
        (PUBLIC_KEY, "", "PublicKey"),
        ("10.2.0.2/32", "valahol", "Address"),
        ("DNS = 10.2.0.1", "DNS = dns.invalid", "DNS"),
        ("budapest:51820", "budapest", "Endpoint"),
        ("budapest:51820", "budapest:99999", "Endpoint"),
        ("budapest:51820", "a b:1", "Endpoint"),
        ("0.0.0.0/0, ::/0", "", "AllowedIPs"),
        ("[Peer]", "MTU = sok\n[Peer]", "MTU"),
        ("[Peer]", "[Peer]\nEndpoint = a:1\n[Peer]", "csak egy"),
        ("[Interface]", "", "Interface"),
    ],
)
def test_wrong_configuration_names_the_field_without_its_value(old, new, named):
    with pytest.raises(InvalidRequest) as error:
        parse(config().replace(old, new))
    assert named in str(error.value)
    assert KEY not in str(error.value)


def test_connection_settings_never_open_a_way_around_the_tunnel(run, movie):
    wishes = Connection(port=45678, forwards_port=True, encryption="required", utp=True)
    names = ("listen_interfaces", "enable_upnp", "enable_natpmp", "enable_outgoing_utp", "out_enc_policy")
    listen = "0.0.0.0:6881,[::]:6881s"
    direct: dict[str, Any] = dict(network_settings(listen, Direct(), wishes))
    assert [direct[name] for name in names] == ["0.0.0.0:45678,[::]:45678s", True, True, True, 0]
    tunnelled: dict[str, Any] = dict(network_settings(listen, Proxy(1, "a", "b"), wishes))
    assert [tunnelled[name] for name in names] == ["127.0.0.1:0", False, False, False, 0]
    assert direct.keys() <= tunnelled.keys()  # nothing of the direct one is left when they change
    usual: dict[str, Any] = dict(network_settings(listen, Direct(), Connection()))
    assert [usual[name] for name in names] == [listen, False, False, True, 1]

    port = int(listen_address().rpartition(":")[2])
    with run() as server:
        turn_on(server, "budapest")
        engine = server.services.engine
        used = lambda: dict[str, Any](engine._session._session.get_settings())  # noqa: E731
        # Without asking a real router for anything.
        server.client.portal.call(engine.use_connection, Connection(port=port, encryption="required"))
        assert (used()["listen_interfaces"], used()["out_enc_policy"]) == ("127.0.0.1:0", 0)
        server.call(server.services.vpn.turn_off)
        assert (used()["listen_interfaces"], used()["out_enc_policy"]) == (f"127.0.0.1:{port}", 0)


class Trace(BaseHTTPRequestHandler):
    """Tells the caller which address it comes from."""

    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(f"fl=1\nip={self.client_address[0]}\nloc=HU\n".encode())

    def log_message(self, format, *args):
        pass


def test_test_tells_which_address_others_see(run, monkeypatch):
    with ThreadingHTTPServer(("0.0.0.0", 0), Trace) as site, run() as server:
        Thread(target=site.serve_forever, daemon=True).start()
        monkeypatch.setattr("hunsource.areas.vpn._probe._TRACE", f"http://127.0.0.1:{site.server_port}/trace")
        vpn = server.services.vpn
        with pytest.raises(InvalidRequest, match="kapcsold be"):
            server.call(vpn.test)
        turn_on(server, "budapest")
        found = server.call(vpn.test)
        assert (found.address, found.country, found.own_address) == (FAR_END, "HU", "127.0.0.1")
        site.shutdown()


# After a refusal of the proxy, httpx2 leaves closing its own connection to the garbage collector.
@pytest.mark.filterwarnings("ignore::pytest.PytestUnraisableExceptionWarning")
def test_test_fails_if_nothing_gets_through(run, monkeypatch):
    with run() as server:
        turn_on(server, "budapest")
        monkeypatch.setattr("hunsource.areas.vpn._probe._TRACE", "http://127.0.0.1:1/")
        with pytest.raises(Unavailable, match="nem érhető el az internet"):
            server.call(server.services.vpn.test)
        gc.collect()
    with run() as server:
        server.call(server.services.vpn.turn_off)
        for old in server.services.vpn.state.servers:
            server.call(server.services.vpn.remove_server, old.id)
        turn_on(server, "silent", wait=False)
        with pytest.raises(Unavailable, match="nem kapcsolódik"):
            server.call(server.services.vpn.test)
