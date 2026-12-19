"""The encrypted entrance, with real connections and certificates made for the test."""

import socket
import ssl
from typing import Any

import httpx2 as httpx
import pytest
import trustme

from hunsource.adapters.https import HttpsServer
from tests.swarm import listen_address, torrent_file

MOVIE = "tt1234567"
NAME = "192-168-1-2.local-ip.medicmobile.org"
SERVICE = "local-ip.medicmobile.org/keys"
PASSWORD = "hosszú jelszó"


def pem(certificate: trustme.LeafCert) -> tuple[str, str]:
    chain = "".join(blob.bytes().decode() for blob in certificate.cert_chain_pems)
    return chain, certificate.private_key_pem.bytes().decode()


class Authority:
    """Issues the certificates, and is trusted by the visitor."""

    def __init__(self) -> None:
        self.ca = trustme.CA()

    def issue(self, name: str = "*.local-ip.medicmobile.org") -> dict[str, str]:
        certificate, key = pem(self.ca.issue_cert(name))
        return {"fullchain": certificate, "privkey": key}

    def get(self, port: int, path: str, name: str = NAME, **options: Any) -> httpx.Response:
        context = ssl.create_default_context()
        self.ca.configure_trust(context)
        with httpx.Client(verify=context, trust_env=False) as visitor:
            return visitor.request(
                options.pop("method", "GET"),
                f"https://127.0.0.1:{port}{path}",
                headers={"Host": f"{name}:{port}", "X-HunSource": "1"},
                extensions={"sni_hostname": name},
                **options,
            )


@pytest.fixture
def authority() -> Authority:
    return Authority()


@pytest.fixture
def port() -> int:
    return int(listen_address().partition(":")[2])


class Admin:
    def __init__(self, server) -> None:
        self._client = server.client
        login = {"name": "anna", "password": PASSWORD}
        if self("GET", "/session")["needs_setup"]:
            self("POST", "/session/setup", 204, login)
        else:
            self("POST", "/session", 204, login)

    def __call__(self, method: str, path: str, status: int = 200, body: Any = None) -> Any:
        response = self._client.request(method, f"/web{path}", json=body, headers={"X-HunSource": "1"})
        assert response.status_code == status, response.text
        return response.json() if response.content else None


def test_everything_works_on_the_encrypted_address(run_server, catalogs, ncore, authority, port):
    catalogs.answers[SERVICE] = authority.issue()
    ncore.add("1", torrent_file("Film.1080p", ["film.mkv"]), imdb_id=MOVIE)
    with run_server(https_port=port, public_url=None) as server:
        admin = Admin(server)
        assert admin("GET", "/https")["source"] == "off"
        with pytest.raises(httpx.ConnectError):
            authority.get(port, "/api/health")
        admin("PUT", "/https", 204, {"source": "local"})
        assert admin("GET", "/https") | {"local_address": None} == {
            "source": "local",
            "port": port,
            "problem": None,
            "local_address": None,
        }
        # A player that uses the encrypted address gets encrypted links.
        streams = authority.get(port, f"/api/{server.api_key}/stremio/stream/movie/{MOVIE}.json").json()
        assert streams["streams"][0]["url"].startswith(f"https://{NAME}:{port}/api/{server.api_key}/stream/")
        assert server.streams("movie", MOVIE)[0]["url"].startswith("http://testserver/api/")
        login = {"name": "anna", "password": PASSWORD}
        answer = authority.get(port, "/web/session", method="POST", json=login)
        assert "; Secure" in answer.headers["set-cookie"]

    catalogs.answers[SERVICE] = 500  # after a restart the stored certificate is enough
    with run_server(https_port=port, public_url=None) as server:
        admin = Admin(server)
        assert authority.get(port, "/api/health").json() == {"success": True}
        assert "nem érhető el" in admin("GET", "/https")["problem"]
        admin("PUT", "/https", 204, {"source": "off"})
        with pytest.raises(httpx.ConnectError):
            authority.get(port, "/api/health")


def test_unavailable_service_changes_nothing(run_server, catalogs, port):
    with run_server(https_port=port) as server:
        admin = Admin(server)
        for answer in (500, {"fullchain": "x"}):
            catalogs.answers[SERVICE] = answer
            admin("PUT", "/https", 503, {"source": "local"})
        catalogs.answers[SERVICE] = {"fullchain": "x", "privkey": "y"}
        admin("PUT", "/https", 400, {"source": "local"})
        assert admin("GET", "/https")["source"] == "off"


def test_own_certificate(run_server, authority, port):
    with run_server(https_port=port) as server:
        admin = Admin(server)
        certificate, key = pem(authority.ca.issue_cert("otthon.invalid"))
        _, other_key = pem(authority.ca.issue_cert("masik.invalid"))
        admin("PUT", "/https/certificate", 204, {"certificate": certificate, "key": key})
        assert authority.get(port, "/api/health", "otthon.invalid").status_code == 200

        # A wrong pair is refused, and the working one stays.
        admin("PUT", "/https/certificate", 400, {"certificate": certificate, "key": other_key})
        admin("PUT", "/https/certificate", 400, {"certificate": "", "key": ""})
        assert authority.get(port, "/api/health", "otthon.invalid").status_code == 200

        # A renewed one takes over without starting again.
        certificate, key = pem(authority.ca.issue_cert("uj.invalid"))
        admin("PUT", "/https/certificate", 204, {"certificate": certificate, "key": key})
        assert authority.get(port, "/api/health", "uj.invalid").status_code == 200
        with pytest.raises(httpx.ConnectError):
            authority.get(port, "/api/health", "otthon.invalid")
        admin("PUT", "/https/certificate", 400, {"certificate": certificate, "key": other_key})
    with run_server(https_port=port):  # the wrong one was not stored either
        assert authority.get(port, "/api/health", "uj.invalid").status_code == 200


def test_key_with_a_password_is_refused_instead_of_asking_for_it(run_server, authority, port):
    from cryptography.hazmat.primitives.serialization import (
        BestAvailableEncryption,
        Encoding,
        PrivateFormat,
        load_pem_private_key,
    )

    certificate, key = pem(authority.ca.issue_cert("otthon.invalid"))
    protected = load_pem_private_key(key.encode(), None).private_bytes(
        Encoding.PEM, PrivateFormat.PKCS8, BestAvailableEncryption(b"titok")
    )
    with run_server(https_port=port) as server:
        body = {"certificate": certificate, "key": protected.decode()}
        Admin(server)("PUT", "/https/certificate", 400, body)


def test_taken_port_is_explained(run_server, catalogs, authority):
    catalogs.answers[SERVICE] = authority.issue()
    with socket.create_server(("0.0.0.0", 0)) as other:
        taken = other.getsockname()[1]
        with run_server(https_port=taken) as server:
            answer = Admin(server)("PUT", "/https", 503, {"source": "local"})
    assert f"{taken}-es port foglalt" in answer["detail"]


@pytest.mark.parametrize(
    ("host", "address"),
    [
        ("192.168.1.50", "https://192-168-1-50.local-ip.medicmobile.org:7443"),
        ("192-168-1-50.local-ip.medicmobile.org", "https://192-168-1-50.local-ip.medicmobile.org:7443"),
        ("127.0.0.1", None),
        ("8.8.8.8", None),
        ("localhost", None),
        ("gonosz.local-ip.medicmobile.org.invalid", None),
        (None, None),
    ],
)
def test_local_address(host, address, tmp_path):
    https = HttpsServer(None, tmp_path, 7443)  # type: ignore[arg-type]  (the settings are not used)
    assert https.local_address(host) == address


def test_address_behind_a_proxy(run_server, ncore):
    """The proxy unpacks the encryption, and may hide the original address."""
    ncore.add("1", torrent_file("Film.1080p", ["film.mkv"]), imdb_id=MOVIE)
    with run_server(public_url="https://otthon.invalid/") as server:
        assert server.streams("movie", MOVIE)[0]["url"].startswith("https://otthon.invalid/api/")
        for host, is_secure in (("otthon.invalid", True), ("192.168.1.2", False)):
            server.client.cookies.clear()
            path = "/web/session/setup" if is_secure else "/web/session"
            answer = server.client.post(
                path,
                json={"name": "anna", "password": PASSWORD},
                headers={"X-HunSource": "1", "Host": host},
            )
            assert answer.status_code == 204
            assert ("; Secure" in answer.headers["set-cookie"]) == is_secure
