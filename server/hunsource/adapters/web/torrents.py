"""What is on the disk."""

from datetime import UTC, datetime

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from hunsource.adapters.web.access import Access
from hunsource.areas.engine import Engine
from hunsource.areas.retention import KeptTorrent, Retention


class TorrentView(BaseModel):
    info_hash: str
    name: str
    tracker_id: str | None
    watched_at: datetime | None
    is_kept: bool
    in_use: bool
    size: int
    full_size: int
    uploaded: int
    peers: int
    download_rate: int
    upload_rate: int


class Keeping(BaseModel):
    is_kept: bool


class StorageView(BaseModel):
    torrents: list[TorrentView]
    free_space: int


def torrents_router(retention: Retention, engine: Engine, access: Access) -> APIRouter:
    router = APIRouter(prefix="/torrents", dependencies=[Depends(access.admin)])

    @router.get("")
    async def list_torrents() -> StorageView:
        return StorageView(
            torrents=[_view(kept) for kept in await retention.torrents()], free_space=engine.free_space()
        )

    @router.put("/{info_hash}/kept", status_code=204)
    async def keep_torrent(info_hash: str, keeping: Keeping) -> None:
        await retention.keep(info_hash, is_kept=keeping.is_kept)

    @router.delete("/{info_hash}", status_code=204)
    async def delete_torrent(info_hash: str, confirmed: bool = False) -> None:
        """Answers 409 if it may still have to be seeded; then it has to be confirmed."""
        await retention.delete(info_hash, confirmed=confirmed)

    return router


def _view(kept: KeptTorrent) -> TorrentView:
    torrent = kept.torrent
    return TorrentView(
        info_hash=torrent.info_hash,
        name=torrent.name,
        tracker_id=kept.tracker_id,
        watched_at=kept.watched_at.replace(tzinfo=UTC) if kept.watched_at else None,
        is_kept=kept.is_kept,
        in_use=torrent.in_use,
        size=torrent.size,
        full_size=torrent.full_size,
        uploaded=torrent.uploaded,
        peers=torrent.peers,
        download_rate=torrent.download_rate,
        upload_rate=torrent.upload_rate,
    )
