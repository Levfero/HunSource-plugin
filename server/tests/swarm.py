"""A local torrent network for the tests: tracker and seeder on 127.0.0.1, with random contents."""

import hashlib
import random
import socket
import threading
from collections.abc import Iterator, Mapping
from contextlib import contextmanager, suppress
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Self
from urllib.parse import parse_qsl, urlsplit

import libtorrent as lt

PIECE = 64 * 1024
_SETTINGS: "lt.settings_pack" = {
    "enable_dht": False,
    "enable_lsd": False,
    "enable_upnp": False,
    "enable_natpmp": False,
    "alert_mask": lt.alert_category.peer,
    "allow_multiple_connections_per_ip": True,  # here every participant is on 127.0.0.1
    "seeding_outgoing_connections": False,  # the engine under test has to make the connection
}


def listen_address() -> str:
    """A free local address. Port 0 will not do: on Windows the port given for TCP may be taken on UDP."""
    while True:
        with socket.socket() as tcp, socket.socket(type=socket.SOCK_DGRAM) as udp:
            tcp.bind(("127.0.0.1", 0))
            address = tcp.getsockname()
            with suppress(OSError):
                udp.bind(address)
                return f"127.0.0.1:{address[1]}"


def torrent_file(name: str, paths: list[str]) -> bytes:
    """A .torrent file that nobody seeds, for tests that only look at the names. Like most real ones, it
    tells when it was made."""
    files = [{b"length": 1000, b"path": [part.encode() for part in path.split("/")]} for path in paths]
    pieces = hashlib.sha1(name.encode()).digest() * (1 + 1000 * len(paths) // PIECE)
    info = {b"name": name.encode(), b"piece length": PIECE, b"pieces": pieces, b"files": files}
    return lt.bencode({b"creation date": 1_700_000_000, b"info": info})


def port_of(address: str) -> int:
    return int(address.rpartition(":")[2])


class Peer:
    """Another torrent client on the network."""

    def __init__(self, address: str, torrent: bytes, folder: Path, *, seed: bool) -> None:
        self.port = port_of(address)
        self.session = lt.session({**_SETTINGS, "listen_interfaces": address})
        params = lt.add_torrent_params()
        params.ti = lt.torrent_info(torrent)
        params.save_path = str(folder)
        params.flags &= ~(lt.torrent_flags.auto_managed | lt.torrent_flags.paused)
        if seed:
            params.flags |= lt.torrent_flags.seed_mode
        self.handle = self.session.add_torrent(params)


class Swarm:
    """One torrent with one seeder. `files` maps names to contents or just sizes; the same
    `salt` gives the same random contents.

    With `first_bytes` the seeder only has the beginning of each file, until `complete` is called.
    """

    def __init__(
        self,
        root: Path,
        name: str,
        files: Mapping[str, int | bytes],
        salt: str = "",
        first_bytes: int | None = None,
    ) -> None:
        self.contents = {
            path: content if isinstance(content, bytes) else random.Random(salt + path).randbytes(content)
            for path, content in files.items()
        }
        self._root = root
        self._name = name
        self._write_files(first_bytes)
        self._online: set[int] = set()  # ports of the clients signed in to the tracker
        self._peers: list[str] = []
        self._own_ports: set[int] = set()  # the ones among them that belong to the test network
        self._changed = threading.Condition()
        # Every call of the engine under test to the tracker: the event, and the address it came from.
        self.visits: list[tuple[str | None, str]] = []
        self.client_events: list[str] = []  # what the engine under test reported to the tracker
        self._tracker = ThreadingHTTPServer(("127.0.0.1", 0), self._handler())
        threading.Thread(target=self._tracker.serve_forever, daemon=True).start()
        self.torrent = self._create(name, f"http://127.0.0.1:{self._tracker.server_port}/announce")
        self._seed = self._join(root, seed=first_bytes is None)

    def _write_files(self, first_bytes: int | None) -> None:
        for path, content in self.contents.items():
            target = self._root / self._name / path
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(content if first_bytes is None else content[:first_bytes].ljust(len(content)))

    def _join(self, folder: Path, *, seed: bool) -> Peer:
        address = listen_address()
        # It calls the tracker as soon as it exists, and must not be taken for the engine under test.
        self._own_ports.add(port_of(address))
        peer = Peer(address, self.torrent, folder, seed=seed)
        self._wait_online(peer)
        return peer

    def _wait_online(self, peer: Peer) -> None:
        with self._changed:
            assert self._changed.wait_for(lambda: peer.port in self._online, 5)

    def _leave(self, peer: Peer) -> None:
        # Wait for the sign-off before destroying the session: otherwise libtorrent would wait for the
        # tracker while holding the GIL, and the test would freeze.
        peer.session.pause()
        with self._changed:
            self._changed.wait_for(lambda: peer.port not in self._online, 5)

    def _create(self, name: str, announce: str) -> bytes:
        content = b"".join(self.contents.values())
        pieces = (content[start : start + PIECE] for start in range(0, len(content), PIECE))
        info = {
            b"name": name.encode(),
            b"piece length": PIECE,
            b"pieces": b"".join(hashlib.sha1(piece).digest() for piece in pieces),
            b"files": [
                {b"length": len(data), b"path": [part.encode() for part in path.split("/")]}
                for path, data in self.contents.items()
            ],
            b"private": 1,
        }
        return lt.bencode({b"announce": announce.encode(), b"info": info})

    def _handler(self) -> type[BaseHTTPRequestHandler]:
        swarm = self

        class Announce(BaseHTTPRequestHandler):
            def do_GET(self) -> None:
                query = dict(parse_qsl(urlsplit(self.path).query, encoding="latin-1"))
                port, event = int(query["port"]), query.get("event")
                if port not in swarm._own_ports:
                    swarm.visits.append((event, self.client_address[0]))
                if event != "stopped":
                    swarm._note(port, event)
                body = swarm._answer(port)
                self.send_response(200)
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                with suppress(ConnectionError):  # a departing client does not always wait for the response
                    self.wfile.write(body)
                if event == "stopped":
                    # Only after the response: whoever waits for the sign-off destroys the session next.
                    swarm._note(port, event)

            def log_message(self, format: str, *args: object) -> None:
                pass

        return Announce

    def _answer(self, port: int) -> bytes:
        others = sorted(self._online - {port})
        peers = b"".join(bytes([127, 0, 0, 1]) + other.to_bytes(2, "big") for other in others)
        return lt.bencode({b"interval": 5, b"min interval": 1, b"peers": peers})

    def _note(self, port: int, event: str | None) -> None:
        with self._changed:
            if event and port not in self._own_ports:
                self.client_events.append(event)
            if event == "stopped":
                self._online.discard(port)
            else:
                self._online.add(port)
            self._changed.notify_all()

    @property
    def uploaded(self) -> int:
        """How much was downloaded from the seeder."""
        return self._seed.handle.status().total_payload_upload

    @property
    def peers(self) -> list[str]:
        """The address each connection to the seeder came from."""
        alerts = self._seed.session.pop_alerts()
        self._peers += [str(a.endpoint[0]) for a in alerts if isinstance(a, lt.incoming_connection_alert)]
        return list(self._peers)

    @property
    def seed_connections(self) -> int:
        return self._seed.handle.status().num_peers

    def complete(self) -> None:
        """From now on the seeder has everything."""
        self._leave(self._seed)
        del self._seed
        self._write_files(None)
        self._seed = self._join(self._root, seed=True)

    def stop_seeding(self) -> None:
        self._leave(self._seed)

    def resume_seeding(self) -> None:
        self._seed.session.resume()
        self._wait_online(self._seed)

    @contextmanager
    def leecher(self, folder: Path) -> Iterator["lt.torrent_handle"]:
        """Another client that wants everything from whoever the tracker offers."""
        peer = self._join(folder, seed=False)
        try:
            yield peer.handle
        finally:
            self._leave(peer)

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *_: object) -> None:
        self._leave(self._seed)
        del self._seed
        self._tracker.shutdown()
        self._tracker.server_close()
