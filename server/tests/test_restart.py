"""The whole program as its own process, restarted from the page."""

import os
import socket
import subprocess
import sys
import time
from pathlib import Path

import httpx2 as httpx
import pytest

from tests.swarm import listen_address

PASSWORD = "hosszú jelszó"


@pytest.mark.skipif(sys.platform == "win32", reason="Windows starts a new process instead of going on as one")
def test_server_starts_again_in_the_same_process(tmp_path):
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]
    environment = os.environ | {
        "HUNSOURCE_DATA_DIR": str(tmp_path),
        "HUNSOURCE_PORT": str(port),
        "HUNSOURCE_TORRENT_LISTEN": listen_address(),
    }
    server = subprocess.Popen(
        [sys.executable, "-m", "hunsource", "serve"], env=environment, cwd=Path(__file__).parents[1]
    )

    def wait_until(answers: bool) -> None:
        deadline = time.monotonic() + 30
        while True:
            try:
                is_up = http.get("/api/health").is_success
            except httpx.HTTPError:
                is_up = False
            if is_up == answers:
                return
            assert time.monotonic() < deadline
            time.sleep(0.01)

    try:
        with httpx.Client(
            base_url=f"http://127.0.0.1:{port}", headers={"X-HunSource": "1"}, timeout=10
        ) as http:
            wait_until(answers=True)
            assert http.post("/web/restart").status_code == 401
            account = {"name": "anna", "password": PASSWORD}
            assert http.post("/web/session/setup", json=account).is_success
            assert http.post("/web/restart").status_code == 202
            wait_until(answers=False)
            wait_until(answers=True)
            assert http.get("/web/session").json()["user"]["name"] == "anna"  # still logged in
            assert server.poll() is None
    finally:
        server.terminate()
        assert server.wait(15) in (0, -15)
