"""Helyi torrenthálózat a tesztekhez: tracker és seeder a 127.0.0.1-en, véletlen tartalommal."""

import hashlib
import random
import threading
import time
from contextlib import suppress
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Self
from urllib.parse import parse_qsl, urlsplit

import libtorrent as lt

PIECE = 64 * 1024


class Swarm:
    """Egy torrent egyetlen seederrel. A `files` név → méret; a tartalom névhez kötött, ismételhető."""

    def __init__(self, root: Path, name: str, files: dict[str, int]) -> None:
        self.contents = {path: random.Random(path).randbytes(size) for path, size in files.items()}
        for path, content in self.contents.items():
            target = root / name / path
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(content)
        self.client_events: list[str] = []  # amit a letöltő kliens a trackernek jelentett
        self._seed_port = 0
        self._seeding = False
        self._seed_signed_off = threading.Event()
        self._tracker = ThreadingHTTPServer(("127.0.0.1", 0), self._handler())
        threading.Thread(target=self._tracker.serve_forever, daemon=True).start()
        self.torrent = self._create(name, f"http://127.0.0.1:{self._tracker.server_port}/announce")
        self._session = lt.session(
            {
                "listen_interfaces": "127.0.0.1:0",
                "enable_dht": False,
                "enable_lsd": False,
                "enable_upnp": False,
                "enable_natpmp": False,
                "allow_multiple_connections_per_ip": True,  # itt minden résztvevő a 127.0.0.1
            }
        )
        params = lt.add_torrent_params()
        params.ti = lt.torrent_info(self.torrent)
        params.save_path = str(root)
        params.flags |= lt.torrent_flags.seed_mode
        params.flags &= ~(lt.torrent_flags.auto_managed | lt.torrent_flags.paused)
        self._seed = self._session.add_torrent(params)
        while not self._session.listen_port():
            time.sleep(0.01)
        self._seed_port = self._session.listen_port()
        self._seeding = True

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
                from_seed = query["port"] == str(swarm._seed_port)
                if not from_seed and "event" in query:
                    swarm.client_events.append(query["event"])
                address = bytes([127, 0, 0, 1]) + swarm._seed_port.to_bytes(2, "big")
                peers = address if swarm._seeding and not from_seed else b""
                body = lt.bencode({b"interval": 5, b"min interval": 1, b"peers": peers})
                self.send_response(200)
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                with suppress(ConnectionError):  # a búcsúzó kliens nem mindig várja meg a választ
                    self.wfile.write(body)
                if from_seed and query.get("event") == "stopped":
                    swarm._seed_signed_off.set()

            def log_message(self, format: str, *args: object) -> None:
                pass

        return Announce

    @property
    def uploaded(self) -> int:
        return self._seed.status().total_payload_upload

    def stop_seeding(self) -> None:
        self._seeding = False
        self._session.pause()
        self._seed_signed_off.wait(5)

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *_: object) -> None:
        # A munkamenetet még a tracker előtt kell elengedni: a libtorrent a bontáskor a GIL-t fogva várna
        # rá, és a következő teszt állna meg.
        if self._seeding:
            self.stop_seeding()
        del self._seed, self._session
        self._tracker.shutdown()
        self._tracker.server_close()
