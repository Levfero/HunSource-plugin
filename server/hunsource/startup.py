"""Puts the program together: every object is created here and passed to its users as a parameter."""

from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from datetime import timedelta

import httpx2 as httpx
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from hunsource.adapters.errors import register_error_handlers
from hunsource.adapters.media import media_router
from hunsource.adapters.stremio import stremio_router
from hunsource.areas.accounts import Accounts
from hunsource.areas.discovery import Discovery
from hunsource.areas.engine import Engine
from hunsource.areas.metadata import Metadata
from hunsource.areas.playback import Playback
from hunsource.areas.retention import Policy, Retention
from hunsource.areas.subtitles import Subtitles
from hunsource.core.config import Config
from hunsource.core.db import Database

VERSION = "0.1.0"


class Services:
    """The areas. `transport` is the connection to the internet; tests can replace it."""

    def __init__(self, config: Config, transport: httpx.AsyncBaseTransport | None = None) -> None:
        self.db = Database(config.database_path)
        self.db.create_tables()
        self.accounts = Accounts(self.db)
        key = config.tmdb_api_key
        self.metadata = Metadata(key.get_secret_value() if key else None, transport)
        self.discovery = Discovery(self.db, self.metadata, transport)
        self.engine = Engine(config.data_dir, config.torrent_listen)
        policy = Policy(timedelta(days=config.keep_days), config.storage_limit)
        self.retention = Retention(self.db, self.discovery, self.engine, policy)
        self.playback = Playback(self.db, self.discovery, self.engine, self.retention, config.signing_key())
        self.subtitles = Subtitles(self.discovery, self.playback, may_borrow=config.borrow_subtitles)

    @asynccontextmanager
    async def running(self) -> AsyncGenerator[None]:
        await self.engine.start()
        try:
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


def create_app(config: Config, services: Services) -> FastAPI:
    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncGenerator[None]:
        async with services.running():
            yield

    app = FastAPI(title="HunSource - Nuvio", version=VERSION, lifespan=lifespan)
    # Needed by players running in a browser. There are no cookies; the key in the URL authenticates.
    app.add_middleware(
        CORSMiddleware, allow_origins=["*"], allow_methods=["GET", "HEAD"], allow_headers=["*"]
    )
    register_error_handlers(app)

    @app.get("/api/health")
    async def health() -> dict[str, bool]:
        return {"ok": True}

    app.include_router(
        stremio_router(
            services.accounts,
            services.discovery,
            services.playback,
            services.subtitles,
            config.base_url,
            VERSION,
        )
    )
    app.include_router(media_router(services.accounts, services.playback, services.subtitles))
    return app
