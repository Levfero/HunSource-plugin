"""The same pages and API over HTTPS, on a port of its own. It can be turned on while the server runs."""

import asyncio
import ipaddress
import logging
import re
import socket
import ssl
import tempfile
from collections.abc import Generator
from contextlib import contextmanager, suppress
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

import httpx2 as httpx
import uvicorn
from fastapi import FastAPI
from pydantic import BaseModel

from hunsource.core.errors import AppError, InvalidRequest, Unavailable
from hunsource.core.log import describe
from hunsource.core.settings import SettingsStore

logger = logging.getLogger(__name__)

# A free service: the name 192-168-1-2.<domain> leads to 192.168.1.2, and everybody gets the same certificate
# with its key. It does not prove who the server is, but players and browsers that insist on HTTPS accept it.
_LOCAL_DOMAIN = "local-ip.medicmobile.org"
_LOCAL_CERTIFICATE = f"https://{_LOCAL_DOMAIN}/keys"
_LOCAL_NAME = re.compile(rf"\d+-\d+-\d+-\d+\.{re.escape(_LOCAL_DOMAIN)}")
_MAX_CERTIFICATE_CHARS = 100_000

# Certificates are replaced every few weeks, both by the service and by programs that renew one's own.
_REFRESH_SECONDS = 12 * 3600
_RETRY_SECONDS = 10 * 60
GOODBYE_SECONDS = 3  # for the requests that are running when the server stops

type Source = Literal["off", "local", "own"]


class HttpsSettings(BaseModel):
    source: Source = "off"


@dataclass(frozen=True, slots=True)
class HttpsState:
    source: Source
    port: int
    problem: str | None


class HttpsServer:
    def __init__(
        self,
        settings: SettingsStore,
        folder: Path,
        port: int,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self._settings = settings
        self._folder = folder
        self._port = port
        self._transport = transport
        self._source: Source = "off"
        self._problem: str | None = None
        self._changing = asyncio.Lock()
        self._server: _Server | None = None
        self._serving: asyncio.Task[None] | None = None
        self._refreshing: asyncio.Task[None] | None = None

    async def start(self, app: FastAPI) -> None:
        self._app = app
        self._source = (await self._settings.load(HttpsSettings)).source
        self._refreshing = asyncio.create_task(self._keep_fresh(), name="https")

    async def close(self) -> None:
        if self._refreshing:
            self._refreshing.cancel()
            await asyncio.gather(self._refreshing, return_exceptions=True)
        await self._stop()

    @property
    def state(self) -> HttpsState:
        return HttpsState(self._source, self._port, self._problem)

    async def turn_off(self) -> None:
        async with self._changing:
            await self._save("off")
            await self._stop()

    async def use_local(self) -> None:
        """Uses the certificate for local addresses."""
        async with self._changing:
            await self._download_local()
            await self._use("local")
            await self._save("local")

    async def use_own(self, certificate: str, key: str) -> None:
        async with self._changing:
            self._store("own", certificate, key)
            await self._use("own")
            await self._save("own")

    def local_address(self, host: str | None) -> str | None:
        """The HTTPS address of a server that can be reached at this local IP address."""
        if host and _LOCAL_NAME.fullmatch(host):
            return f"https://{host}:{self._port}"
        try:
            address = ipaddress.IPv4Address(host or "")
        except ValueError:
            return None
        if not address.is_private or address.is_loopback:
            return None
        return f"https://{str(address).replace('.', '-')}.{_LOCAL_DOMAIN}:{self._port}"

    async def _save(self, source: Source) -> None:
        await self._settings.save(HttpsSettings(source=source))
        self._source, self._problem = source, None

    async def _keep_fresh(self) -> None:
        """Starts with the stored certificate, then looks for a newer one from time to time."""
        with suppress(AppError):
            async with self._changing:
                await self._use_current()
        while True:
            async with self._changing:
                try:
                    if self._source == "local":
                        await self._download_local()
                    await self._use_current()
                    self._problem = None
                except Exception as error:
                    self._problem = str(error) if isinstance(error, AppError) else "A HTTPS nem indítható el."
                    logger.warning("HTTPS-hiba: %s", describe(error))
            await asyncio.sleep(_RETRY_SECONDS if self._problem else _REFRESH_SECONDS)

    async def _use_current(self) -> None:
        if self._source != "off":
            await self._use(self._source)

    async def _use(self, source: Source) -> None:
        """Starts listening, or continues with this certificate; running connections are not interrupted."""
        files = self._files(source)
        if self._server is not None and not self._serving_stopped:
            context = self._server.config.ssl
            assert context is not None
            _load(context, *files)
            return
        _load(ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER), *files)  # an error here is easier to explain
        config = uvicorn.Config(
            self._app,
            ssl_certfile=files[0],
            ssl_keyfile=files[1],
            lifespan="off",
            log_config=None,
            access_log=False,
            timeout_graceful_shutdown=GOODBYE_SECONDS,
        )
        try:
            listener = socket.create_server(("0.0.0.0", self._port))
        except OSError:
            raise Unavailable(f"A {self._port}-es port foglalt, ezért a HTTPS nem indítható el.") from None
        self._server = _Server(config)
        self._serving = asyncio.create_task(self._server.serve([listener]), name="https-server")
        logger.info("HTTPS a %d-es porton.", self._port)

    @property
    def _serving_stopped(self) -> bool:
        return self._serving is None or self._serving.done()

    async def _stop(self) -> None:
        if self._server is not None and self._serving is not None:
            self._server.should_exit = True
            await asyncio.gather(self._serving, return_exceptions=True)
        self._server = self._serving = None

    async def _download_local(self) -> None:
        try:
            async with httpx.AsyncClient(transport=self._transport, timeout=15) as http:
                answer = (await http.get(_LOCAL_CERTIFICATE)).raise_for_status().json()
            certificate, key = str(answer["fullchain"]), str(answer["privkey"])
        except (httpx.HTTPError, ValueError, KeyError, TypeError):
            raise Unavailable("A helyi tanúsítványt adó szolgáltatás most nem érhető el.") from None
        self._store("local", certificate, key)

    def _files(self, source: Source) -> tuple[Path, Path]:
        return self._folder / source / "fullchain.pem", self._folder / source / "privkey.pem"

    def _store(self, source: Source, certificate: str, key: str) -> None:
        """Checks the pair first, so a wrong one never replaces one that works."""
        if len(certificate) + len(key) > _MAX_CERTIFICATE_CHARS:
            raise InvalidRequest("Ez túl hosszú, nem tanúsítvány.")
        files = self._files(source)
        files[0].parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=files[0].parent) as folder:
            checked = Path(folder) / files[0].name, Path(folder) / files[1].name
            for file, text in zip(checked, (certificate, key), strict=True):
                file.touch(mode=0o600)
                file.write_text(text.strip() + "\n", encoding="utf-8")
            _load(ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER), *checked)
            for new, old in zip(checked, files, strict=True):
                new.replace(old)


def _load(context: ssl.SSLContext, certificate: Path, key: Path) -> None:
    try:
        # Without a password a protected key would ask for one on the terminal, and wait forever.
        context.load_cert_chain(certificate, key, password="")
    except FileNotFoundError:
        raise Unavailable("Még nincs tanúsítvány.") from None
    except (OSError, ValueError):  # `ssl.SSLError` is an `OSError`
        raise InvalidRequest("A tanúsítvány vagy a kulcsa hibás, vagy nem tartoznak össze.") from None


class _Server(uvicorn.Server):
    @contextmanager
    def capture_signals(self) -> Generator[None]:
        """The main server handles them; this one is stopped by `HttpsServer.close`."""
        yield
