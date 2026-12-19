"""The tracker accounts of the server."""

from fastapi import APIRouter, Depends, Request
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
    whole_torrents: bool  # downloads everything, not only what is watched
    must_be_whole: bool  # the tracker's rules require it
    heeds_owed: bool  # what has to be seeded is not deleted
    needs_cookie: bool  # instead of a password
    site: str


class WholeTorrents(BaseModel):
    is_on: bool


class OwedSeeds(BaseModel):
    count: bool


class TrackerLogin(BaseModel):
    username: str = Field(min_length=1)
    password: str = Field(default="", repr=False)
    totp_secret: str | None = Field(default=None, repr=False)
    cookie: str | None = Field(default=None, max_length=10_000, repr=False)


class TrackerName(BaseModel):
    id: str
    name: str


def tracker_names_router(discovery: Discovery, access: Access) -> APIRouter:
    """For everybody who wants to order the results by them."""
    router = APIRouter(dependencies=[Depends(access.user)])

    @router.get("/tracker-names")
    async def names() -> list[TrackerName]:
        return [TrackerName(id=state.id, name=state.name) for state in discovery.trackers() if state.username]

    return router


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
                whole_torrents=state.whole_torrents,
                must_be_whole=state.must_be_whole,
                heeds_owed=state.heeds_owed,
                needs_cookie=state.needs_cookie,
                site=state.site,
            )
            for state in discovery.trackers()
        ]

    @router.put("/{tracker_id}", status_code=204)
    async def set_account(request: Request, tracker_id: str, login: TrackerLogin) -> None:
        """Only saves it if the tracker accepts it."""
        credentials = Credentials(
            login.username.strip(),
            login.password,
            login.totp_secret or None,
            login.cookie or None,
            # The page asks for the cookie of the browser that it is open in.
            request.headers.get("User-Agent") if login.cookie else None,
        )
        await discovery.add_tracker(tracker_id, credentials)

    @router.put("/{tracker_id}/whole", status_code=204)
    async def use_whole_torrents(tracker_id: str, whole: WholeTorrents) -> None:
        await discovery.use_whole_torrents(tracker_id, whole.is_on)

    @router.put("/{tracker_id}/owed", status_code=204)
    async def heed_owed_seeds(tracker_id: str, owed: OwedSeeds) -> None:
        """Whether the hit and run list of the tracker counts when something is going to be deleted."""
        await discovery.set_heeds_owed(tracker_id, owed.count)

    @router.delete("/{tracker_id}", status_code=204)
    async def remove_account(tracker_id: str) -> None:
        await discovery.remove_tracker(tracker_id)

    return router
