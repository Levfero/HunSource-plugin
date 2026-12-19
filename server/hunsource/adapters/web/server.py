"""The settings and the log of the server."""

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from hunsource.adapters.web.access import Access
from hunsource.areas.engine import Engine, Limits
from hunsource.areas.metadata import Metadata
from hunsource.areas.retention import Policy, Retention
from hunsource.core.log import LogLine, RecentLog
from hunsource.core.settings import SettingsStore


class SettingsView(BaseModel):
    retention: Policy
    limits: Limits
    has_tmdb_key: bool  # the key itself never leaves the server


class TmdbKey(BaseModel):
    api_key: str | None = Field(repr=False, min_length=1)  # `null` removes it


def server_router(
    settings: SettingsStore,
    retention: Retention,
    engine: Engine,
    metadata: Metadata,
    log: RecentLog,
    access: Access,
) -> APIRouter:
    router = APIRouter(dependencies=[Depends(access.admin)])

    @router.get("/settings")
    async def read_settings() -> SettingsView:
        return SettingsView(
            retention=await retention.policy(),
            limits=await settings.load(Limits),
            has_tmdb_key=await metadata.has_tmdb_key(),
        )

    @router.put("/settings/retention", status_code=204)
    async def set_retention(policy: Policy) -> None:
        await retention.set_policy(policy)

    @router.put("/settings/limits", status_code=204)
    async def set_limits(limits: Limits) -> None:
        await settings.save(limits)
        engine.use_limits(limits)

    @router.put("/settings/tmdb", status_code=204)
    async def set_tmdb_key(key: TmdbKey) -> None:
        await metadata.set_tmdb_key(key.api_key)

    @router.get("/log")
    async def read_log() -> list[LogLine]:
        """The last lines since the start, the newest last."""
        return log.lines()

    return router
