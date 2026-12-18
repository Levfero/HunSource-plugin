"""Itt áll össze a program: minden objektum itt jön létre, és paraméterként jut el a használójához."""

from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

import httpx2 as httpx
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from stremhu.adapters.errors import register_error_handlers
from stremhu.adapters.media import media_router
from stremhu.adapters.stremio import stremio_router
from stremhu.areas.accounts import Accounts
from stremhu.areas.discovery import Discovery
from stremhu.areas.engine import Engine
from stremhu.areas.playback import Playback
from stremhu.core.config import Config
from stremhu.core.db import Database

VERSION = "0.1.0"


class Services:
    """A területek. A `transport` a trackerek HTTP-kapcsolata; tesztben helyettesíthető."""

    def __init__(self, config: Config, transport: httpx.AsyncBaseTransport | None = None) -> None:
        self.db = Database(config.database_path)
        self.db.create_tables()
        self.accounts = Accounts(self.db)
        self.discovery = Discovery(self.db, transport)
        self.engine = Engine(config.downloads_dir, config.torrent_listen)
        self.playback = Playback(self.discovery, self.engine, config.signing_key())

    @asynccontextmanager
    async def running(self) -> AsyncGenerator[None]:
        await self.engine.start()
        try:
            await self.discovery.start()
            yield
        finally:
            await self.engine.close()
            await self.discovery.close()
            self.db.close()


def create_app(config: Config, services: Services) -> FastAPI:
    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncGenerator[None]:
        async with services.running():
            yield

    app = FastAPI(title="StremHU Next", version=VERSION, lifespan=lifespan)
    # A böngészőben futó lejátszóknak kell. Süti nincs, a hitelesítés az URL-ben lévő kulcs.
    app.add_middleware(
        CORSMiddleware, allow_origins=["*"], allow_methods=["GET", "HEAD"], allow_headers=["*"]
    )
    register_error_handlers(app)

    @app.get("/api/health")
    async def health() -> dict[str, bool]:
        return {"ok": True}

    app.include_router(
        stremio_router(services.accounts, services.discovery, services.playback, config.base_url, VERSION)
    )
    app.include_router(media_router(services.accounts, services.playback))
    return app
