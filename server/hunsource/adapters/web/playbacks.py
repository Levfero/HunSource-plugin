"""Who is watching what, and what they have watched."""

from datetime import datetime

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from hunsource.adapters.web.access import Access
from hunsource.areas.accounts import Accounts
from hunsource.areas.playback import Playback
from hunsource.core.clock import with_zone


class PlayingView(BaseModel):
    user: str
    file: str
    torrent: str
    started_at: datetime
    progress: float  # from 0 to 1


class WatchedView(BaseModel):
    user: str
    file: str
    torrent: str
    watched_at: datetime


class PlaybacksView(BaseModel):
    playing: list[PlayingView]
    watched: list[WatchedView]


def playbacks_router(playback: Playback, accounts: Accounts, access: Access) -> APIRouter:
    router = APIRouter(prefix="/playbacks", dependencies=[Depends(access.admin)])

    @router.get("")
    async def list_playbacks() -> PlaybacksView:
        names = {user.id: user.name for user in await accounts.all()}
        return PlaybacksView(
            playing=[
                PlayingView(
                    user=names.get(item.user_id, "?"),
                    file=item.file_name,
                    torrent=item.torrent_name,
                    started_at=with_zone(item.started_at),
                    progress=item.progress,
                )
                for item in playback.playing()
            ],
            watched=[
                WatchedView(
                    user=names[item.user_id],
                    file=item.file_name,
                    torrent=item.torrent_name,
                    watched_at=with_zone(item.watched_at),
                )
                for item in await playback.watched()
                if item.user_id in names  # deleted users are not shown
            ],
        )

    return router
