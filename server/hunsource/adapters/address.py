"""The address of the server, as the one who is asking reaches it."""

from urllib.parse import urlsplit

from fastapi import Request


class Addresses:
    """The same server may have several addresses: an IP address, a name, with and without HTTPS.

    Players keep using the one that the add-on was installed from. `public_url` is only needed behind a proxy
    that hides the original address.
    """

    def __init__(self, public_url: str | None) -> None:
        self._public_url = public_url

    def of(self, request: Request) -> str:
        return self._public_url or f"{request.url.scheme}://{request.url.netloc}"

    def is_secure(self, request: Request) -> bool:
        """Whether the browser uses HTTPS, even if a proxy has already unpacked it."""
        if request.url.scheme == "https":
            return True
        public = urlsplit(self._public_url or "")
        return public.scheme == "https" and public.hostname == request.url.hostname
