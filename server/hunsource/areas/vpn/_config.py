"""Reads the WireGuard files of VPN providers, and writes the one our tunnel needs.

Error messages name the field, but never contain its value: it may be a key.
"""

import base64
import binascii
import ipaddress
import re
from dataclasses import dataclass, field

from hunsource.areas.engine import Proxy
from hunsource.core.errors import InvalidRequest

_MAX_CHARS = 16 * 1024
# If the file names no server for resolving names. Without one the names of the trackers would be resolved
# outside of the tunnel.
_USUAL_DNS = ("1.1.1.1",)
_PING_SECONDS = 5
_LISTS = ("address", "dns", "allowedips")  # these may stand in several lines, which add up
_ENDPOINT = re.compile(r"(?P<host>\[[0-9A-Fa-f:.]+\]|[A-Za-z0-9.-]{1,253}):(?P<port>\d{1,5})")


@dataclass(frozen=True, slots=True)
class WireGuard:
    private_key: str = field(repr=False)
    addresses: tuple[str, ...]
    dns: tuple[str, ...]
    mtu: int | None
    public_key: str
    preshared_key: str | None = field(repr=False)
    endpoint: str
    allowed_ips: tuple[str, ...]
    keepalive: int | None


def parse(text: str) -> WireGuard:
    """Only what is listed here is used; anything else, e.g. a command to run, is left out."""
    if len(text) > _MAX_CHARS:
        raise InvalidRequest("Ez túl hosszú, nem WireGuard-konfiguráció.")
    interface, peer = _sections(text)
    return WireGuard(
        private_key=_key(interface, "PrivateKey"),
        addresses=_addresses(interface, "Address"),
        dns=_dns(interface.get("dns", "")) or _USUAL_DNS,
        mtu=_number(interface, "MTU", 576, 9000),
        public_key=_key(peer, "PublicKey"),
        preshared_key=_key(peer, "PresharedKey") if peer.get("presharedkey") else None,
        endpoint=_endpoint(peer),
        allowed_ips=_addresses(peer, "AllowedIPs"),
        keepalive=_number(peer, "PersistentKeepalive", 0, 65535),
    )


def render(config: WireGuard, proxy: Proxy) -> str:
    """The configuration of wireproxy: the tunnel, and a SOCKS5 proxy that leads into it.

    It keeps pinging the first name server through the tunnel, so we know whether the tunnel really works.
    """
    ping = next((address for address in config.dns if ":" not in address), config.dns[0])
    lines = [
        "[Interface]",
        f"PrivateKey = {config.private_key}",
        f"Address = {', '.join(config.addresses)}",
        f"DNS = {', '.join(config.dns)}",
        *([f"MTU = {config.mtu}"] if config.mtu else []),
        f"CheckAlive = {ping}",
        f"CheckAliveInterval = {_PING_SECONDS}",
        "[Peer]",
        f"PublicKey = {config.public_key}",
        *([f"PresharedKey = {config.preshared_key}"] if config.preshared_key else []),
        f"Endpoint = {config.endpoint}",
        f"AllowedIPs = {', '.join(config.allowed_ips)}",
        *([f"PersistentKeepalive = {config.keepalive}"] if config.keepalive else []),
        "[Socks5]",
        f"BindAddress = 127.0.0.1:{proxy.port}",
        f"Username = {proxy.username}",
        f"Password = {proxy.password}",
    ]
    return "\n".join(lines) + "\n"


def _sections(text: str) -> tuple[dict[str, str], dict[str, str]]:
    sections: dict[str, dict[str, str]] = {}
    values: dict[str, str] = {}
    for line in text.splitlines():
        content = line.partition("#")[0].strip()
        if content.startswith("["):
            name = content.strip("[]").strip().lower()
            if name in sections:
                raise InvalidRequest("A konfigurációban csak egy [Interface] és egy [Peer] rész lehet.")
            values = sections[name] = {}
        elif "=" in content:
            name, _, value = content.partition("=")
            name, value = name.strip().lower(), value.strip()
            values[name] = f"{values[name]},{value}" if name in _LISTS and name in values else value
    if "interface" not in sections or "peer" not in sections:
        raise InvalidRequest("Ez nem WireGuard-konfiguráció: hiányzik az [Interface] vagy a [Peer] rész.")
    return sections["interface"], sections["peer"]


def _wrong(name: str) -> InvalidRequest:
    return InvalidRequest("A WireGuard-konfigurációban hiányzik vagy hibás ez a mező: {name}.", name=name)


def _key(section: dict[str, str], name: str) -> str:
    value = section.get(name.lower(), "")
    try:
        if len(base64.b64decode(value, validate=True)) == 32:
            return value
    except (binascii.Error, ValueError):
        pass
    raise _wrong(name)


def _addresses(section: dict[str, str], name: str) -> tuple[str, ...]:
    try:
        found = tuple(str(ipaddress.ip_interface(item)) for item in _items(section.get(name.lower(), "")))
    except ValueError:
        found = ()
    if not found:
        raise _wrong(name)
    return found


def _dns(value: str) -> tuple[str, ...]:
    """The name servers. A domain to search in may also stand among them, which is of no use here."""
    items = _items(value)
    found: list[str] = []
    for item in items:
        try:
            found.append(str(ipaddress.ip_address(item)))
        except ValueError:
            continue
    if items and not found:
        raise _wrong("DNS")
    return tuple(found)


def _items(value: str) -> list[str]:
    return [item.strip() for item in value.split(",") if item.strip()]


def _endpoint(peer: dict[str, str]) -> str:
    found = _ENDPOINT.fullmatch(peer.get("endpoint", ""))
    if found is None or not 0 < int(found["port"]) < 65536:
        raise _wrong("Endpoint")
    return found[0]


def _number(section: dict[str, str], name: str, low: int, high: int) -> int | None:
    value = section.get(name.lower())
    if not value:
        return None
    if not value.isdecimal() or not low <= int(value) <= high:
        raise _wrong(name)
    return int(value)
