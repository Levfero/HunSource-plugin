"""The settings, the backups and the log of the server."""

import logging
from collections.abc import Callable
from typing import Annotated

from fastapi import APIRouter, Depends, Query
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from hunsource.adapters.web.access import Access
from hunsource.areas.cloud import Cloud
from hunsource.areas.engine import Connection, Engine, Limits
from hunsource.areas.metadata import Metadata
from hunsource.areas.retention import Policy, Retention
from hunsource.core.backup import Backup, Backups
from hunsource.core.log import LogLine, RecentLog
from hunsource.core.settings import SettingsStore

logger = logging.getLogger(__name__)


class SettingsView(BaseModel):
    retention: Policy
    limits: Limits
    connection: Connection
    has_tmdb_key: bool  # the key itself never leaves the server
    has_torbox_key: bool
    kept_from_torbox: list[str]  # the trackers whose torrents are not uploaded there


class TmdbKey(BaseModel):
    api_key: str | None = Field(repr=False, min_length=1)  # `null` removes it


class TorBoxKey(BaseModel):
    api_key: str | None = Field(repr=False, min_length=1, max_length=200)  # `null` removes it


class TorBoxUploads(BaseModel):
    kept_trackers: list[str] = Field(max_length=100)


def server_router(
    settings: SettingsStore,
    retention: Retention,
    engine: Engine,
    metadata: Metadata,
    cloud: Cloud,
    backups: Backups,
    log: RecentLog,
    restart: Callable[[], None],
    access: Access,
) -> APIRouter:
    router = APIRouter(dependencies=[Depends(access.admin)])

    @router.get("/settings")
    async def read_settings() -> SettingsView:
        return SettingsView(
            retention=await retention.policy(),
            limits=await settings.load(Limits),
            connection=await settings.load(Connection),
            has_tmdb_key=await metadata.has_tmdb_key(),
            has_torbox_key=cloud.is_on,
            kept_from_torbox=sorted(cloud.kept_from_upload),
        )

    @router.put("/settings/retention", status_code=204)
    async def set_retention(policy: Policy) -> None:
        await retention.set_policy(policy)

    @router.put("/settings/limits", status_code=204)
    async def set_limits(limits: Limits) -> None:
        await settings.save(limits)
        engine.use_limits(limits)

    @router.put("/settings/connection", status_code=204)
    async def set_connection(connection: Connection) -> None:
        await settings.save(connection)
        engine.use_connection(connection)

    @router.put("/settings/tmdb", status_code=204)
    async def set_tmdb_key(key: TmdbKey) -> None:
        await metadata.set_tmdb_key(key.api_key)

    @router.put("/settings/torbox", status_code=204)
    async def set_torbox_key(key: TorBoxKey) -> None:
        await cloud.set_key(key.api_key)

    @router.put("/settings/torbox/uploads", status_code=204)
    async def set_torbox_uploads(uploads: TorBoxUploads) -> None:
        await cloud.keep_from_upload(uploads.kept_trackers)

    @router.get("/backups")
    async def list_backups() -> list[Backup]:
        """The newest first."""
        return backups.all()

    @router.post("/backups", status_code=201)
    async def make_backup() -> Backup:
        return await backups.make()

    @router.get("/backups/{backup}", response_class=FileResponse)
    async def download_backup(backup: str) -> FileResponse:
        return FileResponse(backups.file(backup), filename=backup)

    @router.get("/log")
    async def read_log(
        limit: Annotated[int, Query(ge=1, le=5000)] = 200, only_problems: bool = False, search: str = ""
    ) -> list[LogLine]:
        """The last lines that match, also from before the last start; the newest last."""
        return log.lines(limit, only_problems=only_problems, search=search)

    @router.post("/restart", status_code=202)
    async def restart_server() -> None:
        """Running playbacks are interrupted for a few seconds."""
        logger.info("Újraindítás a felületről.")
        restart()

    return router
