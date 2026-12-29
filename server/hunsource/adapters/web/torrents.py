"""What is on the disk."""

from datetime import datetime

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from hunsource.adapters.language import ShownLanguage, in_language
from hunsource.adapters.web.access import Access
from hunsource.areas.accounts import Accounts
from hunsource.areas.discovery import available_trackers
from hunsource.areas.engine import Engine, TorrentDetails
from hunsource.areas.retention import KeptTorrent, Retention
from hunsource.core.clock import with_zone
from hunsource.core.errors import NotFound


class TorrentView(BaseModel):
    info_hash: str
    name: str
    tracker: str | None  # its name
    page: str | None  # of the torrent on the tracker's site
    watched_at: datetime | None
    is_kept: bool
    is_whole: bool  # everything is downloaded, not only what is watched
    heeds_owed: bool  # whether it matters if it has to be seeded; if not, the next one is none
    is_owed: bool | None  # whether the tracker requires seeding it; none: not known (yet)
    time_left: str | None  # until then, in the tracker's own words
    owed_until: datetime | None  # the same as a time, if it can be told
    due_at: datetime | None  # from when it may be deleted once it is not owed; none: not by its age
    in_use: bool
    size: int
    full_size: int
    uploaded: int
    peers: int
    download_rate: int
    upload_rate: int
    started_by: str | None = None


class Keeping(BaseModel):
    is_kept: bool


class WholeTorrent(BaseModel):
    is_on: bool


class StorageView(BaseModel):
    torrents: list[TorrentView]
    free_space: int
    problem: str | None  # why nothing new can be downloaded


class CleanupResult(BaseModel):
    removed: list[str]


def torrents_router(retention: Retention, engine: Engine, accounts: Accounts, access: Access) -> APIRouter:
    router = APIRouter(prefix="/torrents", dependencies=[Depends(access.admin)])

    @router.get("")
    async def list_torrents(language: ShownLanguage) -> StorageView:
        names = {user.id: user.name for user in await accounts.all()}
        return StorageView(
            torrents=[_view(kept, names) for kept in await retention.torrents()],
            free_space=engine.free_space(),
            problem=in_language(await engine.storage_problem(), language),
        )

    @router.post("/cleanup")
    async def clean_up_now() -> CleanupResult:
        """Runs the same check as the daily cleanup right now, and returns what was deleted."""
        return CleanupResult(removed=await retention.clean_up())

    @router.get("/{info_hash}")
    async def read_torrent(info_hash: str) -> TorrentDetails:
        if (details := engine.details(info_hash)) is None:
            raise NotFound("Nincs ilyen torrent.")
        return details

    @router.put("/{info_hash}/kept", status_code=204)
    async def keep_torrent(info_hash: str, keeping: Keeping) -> None:
        await retention.keep(info_hash, is_kept=keeping.is_kept)

    @router.put("/{info_hash}/whole", status_code=204)
    async def use_whole_torrent(info_hash: str, whole: WholeTorrent) -> None:
        """Takes effect at once. The setting of the tracker does not count for this torrent any more."""
        await retention.use_whole(info_hash, whole.is_on)

    @router.delete("/{info_hash}", status_code=204)
    async def delete_torrent(info_hash: str, confirmed: bool = False) -> None:
        """Answers 409 if it may still have to be seeded; then it has to be confirmed."""
        await retention.delete(info_hash, confirmed=confirmed)

    return router


def _view(kept: KeptTorrent, names: dict[str, str]) -> TorrentView:
    torrent = kept.torrent
    tracker = available_trackers().get(kept.tracker_id or "")
    return TorrentView(
        info_hash=torrent.info_hash,
        name=torrent.name,
        tracker=tracker.name if tracker else None,
        page=tracker.page_of(kept.torrent_id) if tracker and kept.torrent_id else None,
        watched_at=with_zone(kept.watched_at),
        is_kept=kept.is_kept,
        is_whole=torrent.is_whole,
        heeds_owed=kept.heeds_owed,
        is_owed=kept.is_owed,
        time_left=kept.time_left,
        owed_until=with_zone(kept.owed_until),
        due_at=with_zone(kept.due_at),
        in_use=torrent.in_use,
        size=torrent.size,
        full_size=torrent.full_size,
        uploaded=torrent.uploaded,
        peers=torrent.peers,
        download_rate=torrent.download_rate,
        upload_rate=torrent.upload_rate,
        started_by=names.get(kept.started_by) if kept.started_by else None,
    )
