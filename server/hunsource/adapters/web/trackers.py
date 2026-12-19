"""The tracker accounts of the server."""

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from hunsource.adapters.language import ShownLanguage
from hunsource.adapters.web.access import Access
from hunsource.areas.discovery import Credentials, Discovery


class TrackerView(BaseModel):
    id: str
    name: str
    has_two_factor: bool
    username: str | None  # none if there is no account
    problem: str | None  # why the last search failed


class TrackerLogin(BaseModel):
    username: str = Field(min_length=1)
    password: str = Field(min_length=1, repr=False)
    totp_secret: str | None = Field(default=None, repr=False)


def trackers_router(discovery: Discovery, access: Access) -> APIRouter:
    router = APIRouter(prefix="/trackers", dependencies=[Depends(access.admin)])

    @router.get("")
    async def list_trackers(language: ShownLanguage) -> list[TrackerView]:
        return [
            TrackerView(
                id=state.id,
                name=state.name,
                has_two_factor=state.has_two_factor,
                username=state.username,
                problem=state.problem.to(language) if state.problem else None,
            )
            for state in discovery.trackers()
        ]

    @router.put("/{tracker_id}", status_code=204)
    async def set_account(tracker_id: str, login: TrackerLogin) -> None:
        """Only saves it if the tracker accepts it."""
        credentials = Credentials(login.username.strip(), login.password, login.totp_secret or None)
        await discovery.add_tracker(tracker_id, credentials)

    @router.delete("/{tracker_id}", status_code=204)
    async def remove_account(tracker_id: str) -> None:
        await discovery.remove_tracker(tracker_id)

    return router
