"""Gets a certificate from Let's Encrypt, or from any other authority that speaks ACME (RFC 8555).

It proves that the name is ours with a DNS record, so nothing has to be reachable from the internet.
"""

import asyncio
import base64
import hashlib
import json
from collections.abc import Awaitable, Callable
from typing import Any

import httpx2 as httpx
from cryptography import x509
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.asymmetric.utils import decode_dss_signature
from cryptography.hazmat.primitives.hashes import SHA256
from cryptography.hazmat.primitives.serialization import (
    Encoding,
    NoEncryption,
    PrivateFormat,
    load_pem_private_key,
)
from cryptography.x509.oid import NameOID

from hunsource.core.errors import Unavailable

_LETS_ENCRYPT = "https://acme-v02.api.letsencrypt.org/directory"
_POLL_SECONDS = 2
_MAX_POLLS = 60
_MAX_NONCES = 10  # they may expire at any time
_BAD_NONCE = "urn:ietf:params:acme:error:badNonce"

# Publishes a text as the DNS record `_acme-challenge.<host>`, and returns when everybody can see it.
type Prove = Callable[[str], Awaitable[None]]


def new_key() -> str:
    key = ec.generate_private_key(ec.SECP256R1())
    return key.private_bytes(Encoding.PEM, PrivateFormat.PKCS8, NoEncryption()).decode()


class Acme:
    """An account at the authority. It is created by itself when it is used for the first time."""

    def __init__(self, http: httpx.AsyncClient, account_key: str, directory_url: str = _LETS_ENCRYPT) -> None:
        self._http = http
        self._directory_url = directory_url
        key = load_pem_private_key(account_key.encode(), None)
        assert isinstance(key, ec.EllipticCurvePrivateKey)
        self._key = key
        numbers = key.public_key().public_numbers()
        self._jwk = {
            "crv": "P-256",
            "kty": "EC",
            "x": _base64(numbers.x.to_bytes(32, "big")),
            "y": _base64(numbers.y.to_bytes(32, "big")),
        }
        self._directory: dict[str, str] = {}
        self._account: str | None = None
        self._nonce: str | None = None

    async def certificate(self, host: str, prove: Prove) -> tuple[str, str]:
        """The certificate with its chain, and its key."""
        try:
            return await self._certificate(host, prove)
        except (httpx.HTTPError, ValueError, KeyError, TypeError) as error:
            raise Unavailable("A tanúsítvány kiállítója most nem érhető el.") from error

    async def _certificate(self, host: str, prove: Prove) -> tuple[str, str]:
        self._directory = (await self._http.get(self._directory_url)).raise_for_status().json()
        account = await self._post(self._directory["newAccount"], {"termsOfServiceAgreed": True})
        self._account = account.headers["location"]
        order = await self._post(
            self._directory["newOrder"], {"identifiers": [{"type": "dns", "value": host}]}
        )
        for url in order.json()["authorizations"]:
            await self._authorize(url, prove)
        key = new_key()
        await self._post(order.json()["finalize"], {"csr": _base64(_request(host, key))})
        waiting = ("pending", "ready", "processing")
        done = await self._wait(order.headers["location"], "valid", waiting)
        chain = await self._post(done["certificate"], None)
        return chain.text, key

    async def _authorize(self, url: str, prove: Prove) -> None:
        authorization = (await self._post(url, None)).json()
        if authorization["status"] == "valid":  # proved recently
            return
        (challenge,) = (item for item in authorization["challenges"] if item["type"] == "dns-01")
        thumbprint = _base64(hashlib.sha256(_compact(self._jwk)).digest())
        answer = f"{challenge['token']}.{thumbprint}"
        await prove(_base64(hashlib.sha256(answer.encode()).digest()))
        await self._post(challenge["url"], {})
        await self._wait(url, "valid", ("pending",))

    async def _wait(self, url: str, wanted: str, waiting: tuple[str, ...]) -> dict[str, Any]:
        for _ in range(_MAX_POLLS):
            state = (await self._post(url, None)).json()
            if state["status"] == wanted:
                return state
            if state["status"] not in waiting:
                break
            await asyncio.sleep(_POLL_SECONDS)
        raise Unavailable("A tanúsítvány kiállítója nem fogadta el a név igazolását.")

    async def _post(self, url: str, content: dict[str, Any] | None) -> httpx.Response:
        """A signed request; without content it only asks for the state of something."""
        response = await self._send(url, content)
        for _ in range(_MAX_NONCES):
            if response.is_success or _BAD_NONCE not in response.text:
                break
            response = await self._send(url, content)  # with the new nonce that came with the refusal
        if response.status_code == 429:
            raise Unavailable("A tanúsítvány kiállítója most nem fogad több kérést, később újra megpróbálom.")
        if not response.is_success:
            raise Unavailable(
                "A tanúsítvány kiállítója visszautasította a kérést ({status}).", status=response.status_code
            )
        return response

    async def _send(self, url: str, content: dict[str, Any] | None) -> httpx.Response:
        signed = await self._sign(url, content)
        response = await self._http.post(
            url, content=signed, headers={"Content-Type": "application/jose+json"}
        )
        self._nonce = response.headers.get("replay-nonce")
        return response

    async def _sign(self, url: str, content: dict[str, Any] | None) -> bytes:
        if self._nonce is None:
            self._nonce = (await self._http.head(self._directory["newNonce"])).headers["replay-nonce"]
        who = {"kid": self._account} if self._account else {"jwk": self._jwk}
        protected = _base64(_compact({"alg": "ES256", "nonce": self._nonce, "url": url} | who))
        payload = "" if content is None else _base64(_compact(content))
        signature = self._key.sign(f"{protected}.{payload}".encode(), ec.ECDSA(SHA256()))
        r, s = decode_dss_signature(signature)
        raw = r.to_bytes(32, "big") + s.to_bytes(32, "big")
        self._nonce = None
        return _compact({"protected": protected, "payload": payload, "signature": _base64(raw)})


def _request(host: str, key: str) -> bytes:
    private = load_pem_private_key(key.encode(), None)
    assert isinstance(private, ec.EllipticCurvePrivateKey)
    return (
        x509.CertificateSigningRequestBuilder()
        .subject_name(x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, host)]))
        .add_extension(x509.SubjectAlternativeName([x509.DNSName(host)]), critical=False)
        .sign(private, SHA256())
        .public_bytes(Encoding.DER)
    )


def _base64(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


def _compact(value: dict[str, Any]) -> bytes:
    """The form that the fingerprint of the key needs: sorted, and without spaces."""
    return json.dumps(value, sort_keys=True, separators=(",", ":")).encode()
