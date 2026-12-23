"""A certificate authority for the tests, and a visitor who trusts it."""

import ssl
from typing import Any

import httpx2 as httpx
import trustme

NAME = "192-168-1-2.local-ip.medicmobile.org"
SERVICE = "local-ip.medicmobile.org/keys"  # gives the certificate of the local addresses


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
