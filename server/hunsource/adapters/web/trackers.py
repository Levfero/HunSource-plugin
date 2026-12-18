"""The tracker accounts of the server."""

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from hunsource.adapters.web.access import Access
from hunsource.areas.discovery import Credentials, Discovery, TrackerState


class TrackerLogin(BaseModel):
    username: str = Field(min_length=1)
    password: str = Field(min_length=1, repr=False)
    totp_secret: str | None = Field(default=None, repr=False)


def trackers_router(discovery: Discovery, access: Access) -> APIRouter:
    router = APIRouter(prefix="/trackers", dependencies=[Depends(access.admin)])

    @router.get("")
    async def list_trackers() -> list[TrackerState]:
        return discovery.trackers()

    @router.put("/{tracker_id}", status_code=204)
    async def set_account(tracker_id: str, login: TrackerLogin) -> None:
        """Only saves it if the tracker accepts it."""
        credentials = Credentials(login.username.strip(), login.password, login.totp_secret or None)
        await discovery.add_tracker(tracker_id, credentials)

    @router.delete("/{tracker_id}", status_code=204)
    async def remove_account(tracker_id: str) -> None:
        await discovery.remove_tracker(tracker_id)

    return router
