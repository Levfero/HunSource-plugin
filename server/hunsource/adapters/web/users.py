"""Users and their preferences. Everybody can manage their own account, administrators all of them."""

from typing import Annotated

from fastapi import APIRouter, Depends, Request, Response
from pydantic import BaseModel, Field

from hunsource.adapters.web.access import Access, UserView, start_session, view
from hunsource.areas.accounts import Accounts, User
from hunsource.areas.preferences import Preferences, PreferenceStore
from hunsource.core.errors import InvalidRequest


class NewUser(BaseModel):
    name: str
    password: str | None = Field(default=None, repr=False)  # without one the user only has the add-on
    is_admin: bool = False


class UserChange(BaseModel):
    name: str
    is_admin: bool


class PasswordChange(BaseModel):
    current: str | None = Field(default=None, repr=False)  # needed for one's own password
    new: str = Field(repr=False)


def users_router(
    accounts: Accounts, preferences: PreferenceStore, access: Access, base_url: str
) -> APIRouter:
    router = APIRouter(prefix="/users")
    admin = [Depends(access.admin)]
    self_or_admin = [Depends(access.self_or_admin)]

    @router.get("", dependencies=admin)
    async def list_users() -> list[UserView]:
        return [view(user, base_url) for user in await accounts.all()]

    @router.post("", dependencies=admin, status_code=201)
    async def add_user(new: NewUser) -> UserView:
        return view(await accounts.create(new.name, new.password, is_admin=new.is_admin), base_url)

    @router.put("/{user_id}", dependencies=admin)
    async def change_user(user_id: str, change: UserChange) -> UserView:
        await accounts.set_admin(user_id, change.is_admin)
        return view(await accounts.rename(user_id, change.name), base_url)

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
            start_session(request, response, await accounts.start_session(user_id))

    @router.post("/{user_id}/key", dependencies=self_or_admin)
    async def renew_key(user_id: str) -> UserView:
        return view(await accounts.renew_api_key(user_id), base_url)

    @router.get("/{user_id}/preferences", dependencies=self_or_admin)
    async def read_preferences(user_id: str) -> Preferences:
        return await preferences.of((await accounts.get(user_id)).id)

    @router.put("/{user_id}/preferences", dependencies=self_or_admin)
    async def save_preferences(user_id: str, wanted: Preferences) -> Preferences:
        await preferences.save((await accounts.get(user_id)).id, wanted)
        return wanted

    return router
