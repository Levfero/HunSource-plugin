"""Puts the program together: every object is created here and passed to its users as a parameter."""

import logging
import re
from collections.abc import AsyncGenerator, Callable, Sequence
from contextlib import asynccontextmanager

import httpx2 as httpx
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from starlette.types import ASGIApp, Receive, Scope, Send

from hunsource.adapters.address import Addresses
from hunsource.adapters.catalog import catalog_router
from hunsource.adapters.errors import register_error_handlers
from hunsource.adapters.https import HttpsServer
from hunsource.adapters.kodi import kodi_router
from hunsource.adapters.media import media_router
from hunsource.adapters.pages import add_pages
from hunsource.adapters.stremio import stremio_router
from hunsource.adapters.torznab import torznab_router
from hunsource.adapters.web import web_router
from hunsource.areas.accounts import Accounts
from hunsource.areas.cloud import Cloud
from hunsource.areas.discovery import Discovery
from hunsource.areas.engine import Connection, Engine, Limits
from hunsource.areas.metadata import Metadata
from hunsource.areas.playback import Playback
from hunsource.areas.preferences import PreferenceStore
from hunsource.areas.retention import Retention
from hunsource.areas.subtitles import Subtitles
from hunsource.areas.vpn import Vpn
from hunsource.core.backup import Backups
from hunsource.core.config import Config
from hunsource.core.db import Database
from hunsource.core.log import RecentLog
from hunsource.core.settings import SettingsStore

logger = logging.getLogger(__name__)

VERSION = "0.1.0"


class Services:
    """The areas. `transport` is the connection to the internet, and `wireproxy` is how to start the program
    of the VPN; tests can replace them. `log` is the one that is already listening.
    """

    def __init__(
        self,
        config: Config,
        transport: httpx.AsyncBaseTransport | None = None,
        wireproxy: Sequence[str] = ("wireproxy",),
        log: RecentLog | None = None,
    ) -> None:
        self.transport = transport
        self.log = log or RecentLog(config.log_dir)
        self.db = Database(config.database_path)
        self.backups = Backups(self.db, config.data_dir)
        if self.db.is_outdated():
            self.backups.make_now()  # the earlier version could not read it any more
        self.db.prepare()
        self.settings = SettingsStore(self.db)
        self.accounts = Accounts(self.db)
        self.preferences = PreferenceStore(self.db)
        self.metadata = Metadata(self.settings, transport)
        self.discovery = Discovery(self.db, self.metadata, transport)
        self.engine = Engine(config.data_dir, config.torrent_listen)
        self.vpn = Vpn(self.settings, self.engine, wireproxy)
        self.retention = Retention(self.db, self.settings, self.discovery, self.engine, self.accounts)
        self.cloud = Cloud(self.settings, transport)
        self.playback = Playback(
            self.db, self.discovery, self.engine, self.retention, self.cloud, config.signing_key()
        )
        self.subtitles = Subtitles(self.discovery, self.playback)

    @asynccontextmanager
    async def running(self) -> AsyncGenerator[None]:
        logger.info("A HunSource %s elindult.", VERSION)
        await self.engine.start(await self.vpn.network(), await self.settings.load(Connection))
        self.engine.use_limits(await self.settings.load(Limits))
        try:
            await self.vpn.start()
            await self.metadata.start()
            await self.discovery.start()
            await self.cloud.start()
            await self.retention.start()
            self.backups.start()
            try:
                yield
            finally:
                await self.backups.close()
                await self.playback.close()
                await self.retention.close()
        finally:
            await self.engine.close()
            await self.vpn.close()
            await self.cloud.close()
            await self.discovery.close()
            await self.metadata.close()
            self.db.close()
            logger.info("A HunSource leállt.")


def create_app(config: Config, services: Services, restart: Callable[[], None] = lambda: None) -> FastAPI:
    """`restart` stops the server in an orderly way, and starts it again."""
    https = HttpsServer(services.settings, config.certificates_dir, config.https_port, services.transport)
    addresses = Addresses(config.base_url)

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncGenerator[None]:
        async with services.running():
            await https.start(app)
            try:
                yield
            finally:
                await https.close()

    app = FastAPI(title="HunSource", version=VERSION, lifespan=lifespan, openapi_url=None, docs_url=None)
    # Needed by players running in a browser (including on private/local networks); the key in the URL
    # authenticates them. Scoped to player endpoints so the web interface never accepts cross-origin calls.
    app.add_middleware(_PlayerCors)
    register_error_handlers(app)

    @app.get("/api/health", include_in_schema=False)
    async def health() -> dict[str, bool]:
        return {"success": True}

    app.include_router(
        stremio_router(
            services.accounts,
            services.discovery,
            services.playback,
            services.retention,
            services.subtitles,
            services.preferences,
            services.vpn,
            addresses,
            VERSION,
        )
    )
    app.include_router(
        catalog_router(
            services.accounts,
            services.preferences,
            services.discovery,
            services.playback,
            services.retention,
            addresses,
        )
    )
    app.include_router(
        kodi_router(
            services.accounts,
            services.discovery,
            services.playback,
            services.retention,
            services.preferences,
            addresses,
        )
    )
    app.include_router(torznab_router(services.accounts, services.discovery, addresses))
    app.include_router(
        media_router(services.accounts, services.playback, services.subtitles, services.preferences)
    )
    app.include_router(
        web_router(
            services.accounts,
            services.preferences,
            services.discovery,
            services.playback,
            services.settings,
            services.engine,
            services.retention,
            services.metadata,
            services.cloud,
            services.vpn,
            https,
            services.backups,
            services.log,
            restart,
            addresses,
            VERSION,
        )
    )
    add_pages(app, config.web_dir)
    return app


class _PlayerCors:
    """Applies CORS and Private Network Access only to the paths that browser-based players call."""

    def __init__(self, app: ASGIApp) -> None:
        self._app = app
        self._cors = CORSMiddleware(
            app,
            allow_origins=["*"],
            allow_methods=["GET", "HEAD"],
            allow_headers=["*"],
            allow_private_network=True,
            expose_headers=["Accept-Ranges", "Content-Length", "Content-Range"],
        )

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] == "http" and _is_player_path(scope["path"]):
            await self._cors(scope, receive, send)
            return
        await self._app(scope, receive, send)


_PLAYER_API = re.compile(r"^/api/[^/]+/(?:stremio|stream|subtitles)/")


def _is_player_path(path: str) -> bool:
    return _PLAYER_API.match(path) is not None or path in ("/logo.png", "/icon.png")
