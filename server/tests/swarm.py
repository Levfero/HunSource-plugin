"""Helyi torrenthálózat a tesztekhez: tracker és seeder a 127.0.0.1-en, véletlen tartalommal."""

import hashlib
import random
import socket
import threading
from collections.abc import Iterator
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
    "allow_multiple_connections_per_ip": True,  # itt minden résztvevő a 127.0.0.1
    "seeding_outgoing_connections": False,  # a kapcsolatot a vizsgált motornak kell felépítenie
}


def listen_address() -> str:
    """Szabad helyi cím. A 0-s port nem jó: Windowson a TCP-re kapott port UDP-n foglalt lehet."""
    while True:
        with socket.socket() as tcp, socket.socket(type=socket.SOCK_DGRAM) as udp:
            tcp.bind(("127.0.0.1", 0))
            address = tcp.getsockname()
            with suppress(OSError):
                udp.bind(address)
                return f"127.0.0.1:{address[1]}"


class Peer:
    """Egy másik torrentkliens a hálózaton."""

    def __init__(self, torrent: bytes, folder: Path, *, seed: bool) -> None:
        address = listen_address()
        self.port = int(address.rpartition(":")[2])
        self.session = lt.session({**_SETTINGS, "listen_interfaces": address})
        params = lt.add_torrent_params()
        params.ti = lt.torrent_info(torrent)
        params.save_path = str(folder)
        params.flags &= ~(lt.torrent_flags.auto_managed | lt.torrent_flags.paused)
        if seed:
            params.flags |= lt.torrent_flags.seed_mode
        self.handle = self.session.add_torrent(params)


class Swarm:
    """Egy torrent egyetlen seederrel. A `files` név → méret; azonos `salt` azonos tartalmat ad."""

    def __init__(self, root: Path, name: str, files: dict[str, int], salt: str = "") -> None:
        self.contents = {path: random.Random(salt + path).randbytes(size) for path, size in files.items()}
        for path, content in self.contents.items():
            target = root / name / path
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(content)
        self._root = root
        self._online: set[int] = set()  # a trackerre bejelentkezett kliensek portjai
        self._own_ports: set[int] = set()  # ezek közül a tesztháló sajátjai
        self._changed = threading.Condition()
        self.client_events: list[str] = []  # amit a vizsgált motor a trackernek jelentett
        self._tracker = ThreadingHTTPServer(("127.0.0.1", 0), self._handler())
        threading.Thread(target=self._tracker.serve_forever, daemon=True).start()
        self.torrent = self._create(name, f"http://127.0.0.1:{self._tracker.server_port}/announce")
        self._seed = self._join(Peer(self.torrent, root, seed=True))

    def _join(self, peer: Peer) -> Peer:
        self._own_ports.add(peer.port)
        with self._changed:
            assert self._changed.wait_for(lambda: peer.port in self._online, 5)
        return peer

    def _leave(self, peer: Peer) -> None:
        # Bontás előtt meg kell várni a kijelentkezést: a libtorrent különben a GIL-t fogva várna a
        # trackerre, és a teszt állna meg.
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
                if event != "stopped":
                    swarm._note(port, event)
                body = swarm._answer(port)
                self.send_response(200)
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                with suppress(ConnectionError):  # a búcsúzó kliens nem mindig várja meg a választ
                    self.wfile.write(body)
                if event == "stopped":
                    # Csak a válasz után: aki a kijelentkezésre vár, utána rögtön bontja a munkamenetet.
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
        """Ennyit töltöttek le a seedertől."""
        return self._seed.handle.status().total_payload_upload

    @property
    def seed_connections(self) -> int:
        return self._seed.handle.status().num_peers

    def stop_seeding(self) -> None:
        self._leave(self._seed)

    def resume_seeding(self) -> None:
        self._seed.session.resume()
        self._join(self._seed)

    @contextmanager
    def leecher(self, folder: Path) -> Iterator["lt.torrent_handle"]:
        """Egy másik kliens, amely mindent le akar tölteni attól, akit a tracker ajánl."""
        peer = self._join(Peer(self.torrent, folder, seed=False))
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
