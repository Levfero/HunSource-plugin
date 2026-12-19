"""Runs wireproxy: WireGuard as an ordinary program, with a SOCKS5 proxy on this machine as its entrance.

It needs no special rights, so the container does not need any either.
"""

import asyncio
import logging
import os
import re
import secrets
import socket
import time
from collections.abc import AsyncGenerator, Sequence
from contextlib import asynccontextmanager, suppress

from hunsource.areas.engine import Proxy
from hunsource.core.errors import Unavailable

logger = logging.getLogger(__name__)

_STOP_SECONDS = 3
_ANSWER_SECONDS = 2
_REPEAT_SECONDS = 60
_MAX_LINE = 300
_SECRET = re.compile(r"(?i)((?:private|preshared)key|password|username)\s*[=:].*|[A-Za-z0-9+/]{42,43}=*")
# What it says about every request and handshake.
_CHATTER = re.compile(r"DEBUG:|Health metric request|Resolving address")
_TIME = re.compile(r"\d{4}/\d{2}/\d{2} \d{2}:\d{2}:\d{2}\s*")


def new_proxy() -> Proxy:
    """A free port, and a password so that other programs on this machine cannot use the tunnel."""
    return Proxy(_free_port(), secrets.token_urlsafe(12), secrets.token_urlsafe(24))


def _free_port() -> int:
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        return probe.getsockname()[1]


class Tunnel:
    """A running wireproxy."""

    def __init__(self, process: asyncio.subprocess.Process, health_port: int) -> None:
        self._process = process
        self._health_port = health_port

    @property
    def has_stopped(self) -> bool:
        return self._process.returncode is not None

    async def wait(self, seconds: float) -> None:
        """Waits this long, or until the program stops."""
        with suppress(TimeoutError):
            await asyncio.wait_for(self._process.wait(), seconds)

    async def works(self) -> bool:
        """Whether somebody has answered through the tunnel recently."""
        try:
            async with asyncio.timeout(_ANSWER_SECONDS):
                reader, writer = await asyncio.open_connection("127.0.0.1", self._health_port)
                try:
                    writer.write(b"GET /readyz HTTP/1.0\r\nHost: 127.0.0.1\r\n\r\n")
                    return (await reader.readline()).split()[1:2] == [b"200"]
                finally:
                    writer.close()
        except (OSError, TimeoutError):
            return False


@asynccontextmanager
async def tunnel(command: Sequence[str], config: str) -> AsyncGenerator[Tunnel]:
    """Runs wireproxy with this configuration, and stops it at the end."""
    health_port = _free_port()
    # The configuration contains the private key. Through a pipe it never gets on the disk.
    readable, writable = os.pipe()
    try:
        try:
            os.write(writable, config.encode())
        finally:
            os.close(writable)
        process = await asyncio.create_subprocess_exec(
            *(*command, "-c", "/dev/stdin", "-i", f"127.0.0.1:{health_port}"),
            stdin=readable,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.STDOUT,
        )
    except OSError:
        raise Unavailable("A VPN programja (wireproxy) nem indítható el.") from None
    finally:
        os.close(readable)
    output = asyncio.create_task(_log_output(process), name="vpn-output")
    try:
        yield Tunnel(process, health_port)
    finally:
        await _stop(process)
        await output


async def _stop(process: asyncio.subprocess.Process) -> None:
    if process.returncode is not None:
        return
    with suppress(ProcessLookupError):
        process.terminate()
    try:
        await asyncio.wait_for(process.wait(), _STOP_SECONDS)
    except TimeoutError:
        with suppress(ProcessLookupError):
            process.kill()
        await process.wait()


async def _log_output(process: asyncio.subprocess.Process) -> None:
    """Passes on what the program says, without secrets, and the same thing only once a minute."""
    assert process.stdout is not None
    said: dict[str, float] = {}
    async for line in process.stdout:
        text = _TIME.sub("", line.decode("utf-8", "replace")).strip()
        text = _SECRET.sub("***", text)[:_MAX_LINE]
        now = time.monotonic()
        said = {known: at for known, at in said.items() if now - at < _REPEAT_SECONDS}
        if text and text not in said and not _CHATTER.match(text):
            said[text] = now
            logger.info("wireproxy: %s", text)
