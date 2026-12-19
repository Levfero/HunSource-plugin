"""Asks a server on the internet where our requests seem to come from, through the tunnel and without it."""

import time
from dataclasses import dataclass

import httpx2 as httpx
from socksio import SOCKSError

from hunsource.areas.engine import Proxy
from hunsource.core.errors import Unavailable

# Answers with lines such as `ip=203.0.113.7` and `loc=HU`, and asks for nothing in return.
_TRACE = "https://www.cloudflare.com/cdn-cgi/trace"
_SECONDS = 10


@dataclass(frozen=True, slots=True)
class Probe:
    address: str  # what the other downloaders see
    country: str | None  # two letters
    own_address: str | None  # without the VPN; none if it could not be asked
    milliseconds: int  # to connect and get an answer through the tunnel


async def probe(entrance: Proxy) -> Probe:
    proxy = httpx.Proxy(f"socks5h://127.0.0.1:{entrance.port}", auth=(entrance.username, entrance.password))
    started = time.monotonic()
    try:
        seen = await _ask(proxy)
        address = seen["ip"]
    except (httpx.HTTPError, SOCKSError, KeyError):
        raise Unavailable("A VPN-en át most nem érhető el az internet.") from None
    milliseconds = round((time.monotonic() - started) * 1000)
    try:
        own = (await _ask(None))["ip"]
    except (httpx.HTTPError, KeyError):
        own = None
    return Probe(address, seen.get("loc"), own, milliseconds)


async def _ask(proxy: httpx.Proxy | None) -> dict[str, str]:
    async with httpx.AsyncClient(proxy=proxy, timeout=_SECONDS, trust_env=False) as http:
        text = (await http.get(_TRACE)).raise_for_status().text
    return dict(line.split("=", 1) for line in text.splitlines() if "=" in line)
