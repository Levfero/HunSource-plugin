"""Stands in for Let's Encrypt, for the two providers of free names, and for the public name servers."""

import base64
import hashlib
import json
from datetime import UTC, datetime, timedelta
from typing import Any

import httpx2 as httpx
import trustme
from cryptography import x509
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.asymmetric.utils import encode_dss_signature
from cryptography.hazmat.primitives.hashes import SHA256

from tests.fake_catalogs import FakeCatalogs

TOKEN = "a-kulcs"
_AUTHORITY = "acme-v02.api.letsencrypt.org"
_SITE = f"https://{_AUTHORITY}"


class FakeAcme:
    def __init__(self, catalogs: FakeCatalogs, ca: trustme.CA) -> None:
        self._ca = ca
        self.updates: list[dict[str, str]] = []  # what the providers were asked to change
        self.record: str | None = None  # the DNS record that proves the name
        self.refuses: bool = False
        self.issued = 0
        self.lifetime = timedelta(days=90)
        self._nonces: set[str] = set()
        self._requests = 0
        self._account: dict[str, str] = {}  # the public key
        self._host = ""
        self._is_proved = False
        self._certificate = ""
        for host in ("www.duckdns.org", "myaddr.tools"):
            catalogs.sites[host] = self._provider
        for host in ("cloudflare-dns.com", "dns.google"):
            catalogs.sites[host] = self._resolver
        catalogs.sites[_AUTHORITY] = self._authority

    def _provider(self, request: httpx.Request) -> httpx.Response:
        asked = dict(httpx.QueryParams(request.content.decode() or request.url.query.decode()))
        if TOKEN not in (asked.pop("token", None), asked.pop("key", None)):
            return httpx.Response(200, text="KO")
        self.updates.append(asked)
        self.record = asked.get("txt") or asked.get("acme_challenge") or self.record
        return httpx.Response(200, text="OK")

    def _resolver(self, request: httpx.Request) -> httpx.Response:
        assert request.url.params["name"].startswith("_acme-challenge.")
        answer = [{"type": 16, "data": f'"{self.record}"'}] if self.record else []
        return httpx.Response(200, json={"Status": 0, "Answer": answer})

    def _authority(self, request: httpx.Request) -> httpx.Response:
        path = request.url.path
        if path == "/directory":
            names = ("newNonce", "newAccount", "newOrder")
            return httpx.Response(200, json={name: f"{_SITE}/{name}" for name in names})
        if path == "/newNonce":
            return self._answer({})
        protected, payload = self._open(request)
        self._requests += 1
        if self._requests % 4 in (1, 2):  # real ones expire at any time, even twice in a row
            self._nonces.discard(protected["nonce"])
        if protected["nonce"] not in self._nonces:
            return self._answer({"type": "urn:ietf:params:acme:error:badNonce"}, 400)
        self._nonces.remove(protected["nonce"])
        assert protected["url"] == str(request.url)
        match path:
            case "/newAccount":
                return self._answer({}, 201, "/account")
            case "/newOrder":
                self._host = payload["identifiers"][0]["value"]
                self._is_proved, self._certificate = False, ""
                return self._answer(self._order(), 201, "/order")
            case "/order":
                return self._answer(self._order())
            case "/authorization":
                challenges = [
                    {"type": kind, "url": f"{_SITE}/{kind}", "token": f"jel-{kind}"}
                    for kind in ("http-01", "dns-01")
                ]
                status = "invalid" if self.refuses else "valid" if self._is_proved else "pending"
                return self._answer({"status": status, "challenges": challenges})
            case "/dns-01":
                assert payload == {}
                self._is_proved = self.record == self._expected_record()
                return self._answer({})
            case "/finalize":
                assert self._is_proved
                self._issue(_decode(payload["csr"]))
                return self._answer(self._order())
            case "/certificate":
                return self._answer(self._certificate)
        raise AssertionError(path)

    def _order(self) -> dict[str, Any]:
        order = {"authorizations": [f"{_SITE}/authorization"], "finalize": f"{_SITE}/finalize"}
        if not self._certificate:
            return order | {"status": "pending"}
        return order | {"status": "valid", "certificate": f"{_SITE}/certificate"}

    def _answer(self, content: Any, status: int = 200, location: str = "") -> httpx.Response:
        nonce = f"nonce-{len(self._nonces)}-{id(content)}"
        self._nonces.add(nonce)
        headers = {"Replay-Nonce": nonce, "Location": _SITE + location}
        if isinstance(content, str):
            return httpx.Response(status, text=content, headers=headers)
        return httpx.Response(status, json=content, headers=headers)

    def _open(self, request: httpx.Request) -> tuple[dict[str, Any], Any]:
        """Checks the signature the way a real authority does."""
        assert request.headers["content-type"] == "application/jose+json"
        message = json.loads(request.content)
        protected = json.loads(_decode(message["protected"]))
        if request.url.path == "/newAccount":
            self._account = protected["jwk"]
        else:
            assert protected["kid"] == f"{_SITE}/account"
        x, y = (int.from_bytes(_decode(self._account[axis])) for axis in ("x", "y"))
        signature = _decode(message["signature"])
        assert len(signature) == 64
        ec.EllipticCurvePublicNumbers(x, y, ec.SECP256R1()).public_key().verify(
            encode_dss_signature(int.from_bytes(signature[:32]), int.from_bytes(signature[32:])),
            f"{message['protected']}.{message['payload']}".encode(),
            ec.ECDSA(SHA256()),
        )
        return protected, json.loads(_decode(message["payload"]) or "null")

    def _expected_record(self) -> str:
        key = self._account
        text = f'{{"crv":"P-256","kty":"EC","x":"{key["x"]}","y":"{key["y"]}"}}'
        thumbprint = _encode(hashlib.sha256(text.encode()).digest())
        return _encode(hashlib.sha256(f"jel-dns-01.{thumbprint}".encode()).digest())

    def _issue(self, request: bytes) -> None:
        csr = x509.load_der_x509_csr(request)
        names = csr.extensions.get_extension_for_class(x509.SubjectAlternativeName)
        assert csr.is_signature_valid
        assert names.value.get_values_for_type(x509.DNSName) == [self._host]
        now = datetime.now(UTC)
        ca = x509.load_pem_x509_certificate(self._ca.cert_pem.bytes())
        key = serialization.load_pem_private_key(self._ca.private_key_pem.bytes(), None)
        assert isinstance(key, ec.EllipticCurvePrivateKey)
        identifier = ca.extensions.get_extension_for_class(x509.SubjectKeyIdentifier).value
        certificate = (
            x509.CertificateBuilder()
            .subject_name(csr.subject)
            .issuer_name(ca.subject)
            .public_key(csr.public_key())
            .serial_number(x509.random_serial_number())
            .not_valid_before(now - timedelta(hours=1))
            .not_valid_after(now + self.lifetime)
            .add_extension(names.value, critical=False)
            .add_extension(
                x509.AuthorityKeyIdentifier.from_issuer_subject_key_identifier(identifier), critical=False
            )
            .sign(key, SHA256())
        )
        self.issued += 1
        self._certificate = certificate.public_bytes(serialization.Encoding.PEM).decode()


def _decode(text: str) -> bytes:
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


def _encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()
