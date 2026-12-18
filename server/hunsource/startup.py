"""Puts the program together: every object is created here and passed to its users as a parameter."""

from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

import httpx2 as httpx
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from hunsource.adapters.errors import register_error_handlers
from hunsource.adapters.media import media_router
from hunsource.adapters.pages import add_pages
from hunsource.adapters.stremio import stremio_router
from hunsource.adapters.web import web_router
from hunsource.areas.accounts import Accounts
from hunsource.areas.discovery import Discovery
from hunsource.areas.engine import Engine
from hunsource.areas.metadata import Metadata
from hunsource.areas.playback import Playback
from hunsource.areas.preferences import PreferenceStore
from hunsource.areas.retention import Retention
from hunsource.areas.subtitles import Subtitles
from hunsource.core.config import Config
from hunsource.core.db import Database
from hunsource.core.log import RecentLog
from hunsource.core.settings import SettingsStore

VERSION = "0.1.0"


class Services:
    """The areas. `transport` is the connection to the internet; tests can replace it."""

    def __init__(self, config: Config, transport: httpx.AsyncBaseTransport | None = None) -> None:
        self.db = Database(config.database_path)
        self.db.prepare()
        self.log = RecentLog()
        settings = SettingsStore(self.db)
        self.accounts = Accounts(self.db)
        self.preferences = PreferenceStore(self.db)
        self.metadata = Metadata(settings, transport)
        self.discovery = Discovery(self.db, self.metadata, transport)
        self.engine = Engine(config.data_dir, config.torrent_listen)
        self.retention = Retention(self.db, settings, self.discovery, self.engine)
        self.playback = Playback(self.db, self.discovery, self.engine, self.retention, config.signing_key())
        self.subtitles = Subtitles(self.discovery, self.playback)

    @asynccontextmanager
    async def running(self) -> AsyncGenerator[None]:
        self.log.start()
        await self.engine.start()
        try:
            await self.metadata.start()
            await self.discovery.start()
            await self.retention.start()
            try:
                yield
            finally:
                await self.playback.close()
                await self.retention.close()
        finally:
            await self.engine.close()
            await self.discovery.close()
            await self.metadata.close()
            self.db.close()
            self.log.stop()


def create_app(config: Config, services: Services) -> FastAPI:
    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncGenerator[None]:
        async with services.running():
            yield

    app = FastAPI(
        title="HunSource - Nuvio", version=VERSION, lifespan=lifespan, openapi_url=None, docs_url=None
    )
    # Needed by players running in a browser; the key in the URL authenticates them. Cookies are never
    # accepted from other sites, so this does not open the web interface to them.
    app.add_middleware(
        CORSMiddleware, allow_origins=["*"], allow_methods=["GET", "HEAD"], allow_headers=["*"]
    )
    register_error_handlers(app)

    @app.get("/api/health", include_in_schema=False)
    async def health() -> dict[str, bool]:
        return {"ok": True}

    app.include_router(
        stremio_router(
            services.accounts,
            services.discovery,
            services.playback,
            services.subtitles,
            services.preferences,
            config.base_url,
            VERSION,
        )
    )
    app.include_router(media_router(services.accounts, services.playback, services.subtitles))
    app.include_router(
        web_router(
            services.accounts,
            services.preferences,
            services.discovery,
            services.engine,
            services.retention,
            services.metadata,
            services.log,
            config.base_url,
            VERSION,
        )
    )
    add_pages(app, config.web_dir)
    return app
