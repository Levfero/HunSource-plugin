"""Free names that can follow a changing address: DuckDNS and myaddr."""

import asyncio
import re

import httpx2 as httpx

from hunsource.core.errors import InvalidRequest, Unavailable

_DUCKDNS = re.compile(r"[a-z0-9-]+\.duckdns\.org")
_MYADDR = re.compile(r"[a-z0-9-]+\.myaddr\.(?:tools|dev|io)")
# Asked over HTTPS, because the network at home may answer from an old copy.
_RESOLVERS = ("https://cloudflare-dns.com/dns-query", "https://dns.google/resolve")
_TXT = 16
_POLL_SECONDS = 10
_MAX_POLLS = 30


class DynamicName:
    """A name with the key that its owner got from the provider."""

    def __init__(self, http: httpx.AsyncClient, host: str, token: str) -> None:
        if not (_DUCKDNS.fullmatch(host) or _MYADDR.fullmatch(host)):
            raise InvalidRequest("Csak duckdns.org vagy myaddr.tools végű név adható meg.")
        self._http = http
        self._host = host
        self._token = token

    async def point_to(self, ip: str | None) -> None:
        """Without an address, to the one that this server has on the internet."""
        if _DUCKDNS.fullmatch(self._host):
            await self._duckdns(ip=ip or "")
        else:
            await self._myaddr(ip=ip or "self")

    async def prove(self, text: str) -> None:
        """Publishes the text that the certificate authority looks for, and waits until it can be seen."""
        if _DUCKDNS.fullmatch(self._host):
            await self._duckdns(txt=text)
        else:
            await self._myaddr(acme_challenge=text)
        for _ in range(_MAX_POLLS):
            seen = [await self._is_visible(resolver, text) for resolver in _RESOLVERS]
            if True in seen and False not in seen:
                return
            await asyncio.sleep(_POLL_SECONDS)
        raise Unavailable("A név szolgáltatójánál a változás nem jelent meg időben.")

    async def _is_visible(self, resolver: str, text: str) -> bool | None:
        """None if the resolver cannot be asked."""
        try:
            answer = await self._http.get(
                resolver,
                params={"name": f"_acme-challenge.{self._host}", "type": "TXT"},
                headers={"Accept": "application/dns-json"},
            )
            records = answer.raise_for_status().json().get("Answer") or []
        except (httpx.HTTPError, ValueError):
            return None
        return any(record.get("type") == _TXT and text in record.get("data", "") for record in records)

    async def _duckdns(self, **change: str) -> None:
        question = {"domains": self._host.removesuffix(".duckdns.org"), "token": self._token} | change
        await self._update(httpx.Request("GET", "https://www.duckdns.org/update", params=question))

    async def _myaddr(self, **change: str) -> None:
        answer = {"key": self._token} | change
        await self._update(httpx.Request("POST", "https://myaddr.tools/update", data=answer))

    async def _update(self, request: httpx.Request) -> None:
        try:
            answer = await self._http.send(request)
        except httpx.HTTPError:
            # Not even the original error may be kept: its address contains the key.
            raise Unavailable("A név szolgáltatója most nem érhető el.") from None
        if answer.is_server_error or answer.status_code == 429:
            raise Unavailable("A név szolgáltatója most nem érhető el.")
        if not answer.is_success or "OK" not in answer.text:
            raise InvalidRequest("A név szolgáltatója nem fogadta el a nevet vagy a kulcsot.")
