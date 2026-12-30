"""Users and their preferences. Everybody can manage their own account, administrators all of them."""

from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends, Request, Response
from pydantic import BaseModel, Field

from hunsource.adapters.address import Addresses
from hunsource.adapters.web.access import Access, UserView, start_session, view
from hunsource.areas.accounts import Accounts, AgeLimit, Rights, User
from hunsource.areas.metadata import Metadata
from hunsource.areas.playback import Playback
from hunsource.areas.preferences import Preferences, PreferenceStore
from hunsource.areas.retention import Retention
from hunsource.core.clock import with_zone
from hunsource.core.errors import InvalidRequest


class ListedUser(UserView):
    last_active_at: datetime | None  # when they watched anything last


class NewUser(BaseModel):
    name: str
    password: str | None = Field(default=None, repr=False)  # without one the user only has the add-on
    is_admin: bool = False


class UserChange(BaseModel):
    name: str
    is_admin: bool
    max_streams: int | None = Field(default=None, ge=1, le=100)  # at the same time
    max_age: AgeLimit | None  # without a default, so that it cannot be lifted by accident
    max_storage_gb: int | None = Field(default=None, ge=1, le=1_000_000)
    allowed_trackers: list[str] | None = Field(default=None, max_length=50)  # none: all configured trackers
    uses_cloud: bool = True  # also for what is only on the trackers that are not allowed


class PasswordChange(BaseModel):
    current: str | None = Field(default=None, repr=False)  # needed for one's own password
    new: str = Field(repr=False)


def users_router(
    accounts: Accounts,
    preferences: PreferenceStore,
    metadata: Metadata,
    retention: Retention,
    playback: Playback,
    access: Access,
    addresses: Addresses,
) -> APIRouter:
    router = APIRouter(prefix="/users")
    admin = [Depends(access.admin)]
    self_or_admin = [Depends(access.self_or_admin)]

    @router.get("", dependencies=admin)
    async def list_users(request: Request) -> list[ListedUser]:
        usage = retention.usage_by_user()
        active = await playback.last_active()
        address = addresses.of(request)
        return [
            ListedUser(
                **view(user, address, used_storage_bytes=usage.get(user.id, 0)).model_dump(),
                last_active_at=with_zone(active.get(user.id)),
            )
            for user in await accounts.all()
        ]

    @router.post("", dependencies=admin, status_code=201)
    async def add_user(request: Request, new: NewUser) -> UserView:
        created = await accounts.create(new.name, new.password, is_admin=new.is_admin)
        return view(created, addresses.of(request))

    @router.put("/{user_id}", dependencies=admin)
    async def change_user(request: Request, user_id: str, change: UserChange) -> UserView:
        is_new_limit = change.max_age not in (None, (await accounts.get(user_id)).max_age)
        if is_new_limit and not await metadata.has_tmdb_key():
            raise InvalidRequest("A korhatárhoz TMDb-kulcs kell, a Szerver oldalon adhatod meg.")
        rights = Rights(
            is_admin=change.is_admin,
            max_streams=change.max_streams,
            max_age=change.max_age,
            max_storage_gb=change.max_storage_gb,
            allowed_trackers=change.allowed_trackers,
            uses_cloud=change.uses_cloud,
        )
        return view(
            await accounts.change(user_id, change.name, rights),
            addresses.of(request),
            used_storage_bytes=retention.used_bytes(user_id),
        )

    @router.delete("/{user_id}", status_code=204)
    async def delete_user(user_id: str, asking: Annotated[User, Depends(access.admin)]) -> None:
        if user_id == asking.id:
            raise InvalidRequest("A saját fiókodat nem törölheted.")
        await accounts.delete(user_id)

    @router.put("/{user_id}/password", status_code=204)
    async def change_password(
        request: Request,
        response: Response,
        user_id: str,
        change: PasswordChange,
        asking: Annotated[User, Depends(access.self_or_admin)],
    ) -> None:
        if user_id == asking.id:
            await accounts.check_password(asking, change.current or "")
        await accounts.set_password(user_id, change.new)
        if user_id == asking.id:  # the change has ended every session, this one too
            token = await accounts.start_session(user_id)
            start_session(response, token, is_secure=addresses.is_secure(request))

    @router.post("/{user_id}/key", dependencies=self_or_admin)
    async def renew_key(request: Request, user_id: str) -> UserView:
        return view(
            await accounts.renew_api_key(user_id),
            addresses.of(request),
            used_storage_bytes=retention.used_bytes(user_id),
        )

    @router.get("/{user_id}/preferences", dependencies=self_or_admin)
    async def read_preferences(user_id: str) -> Preferences:
        return await preferences.of((await accounts.get(user_id)).id)

    @router.put("/{user_id}/preferences", dependencies=self_or_admin)
    async def save_preferences(user_id: str, wanted: Preferences) -> Preferences:
        await preferences.save((await accounts.get(user_id)).id, wanted)
        return wanted

    return router
