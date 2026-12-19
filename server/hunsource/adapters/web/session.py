"""Logging in and out, and the first start."""

from fastapi import APIRouter, Request, Response
from pydantic import BaseModel, Field

from hunsource.adapters.address import Addresses
from hunsource.adapters.web.access import UserView, end_session, session_token, start_session, view
from hunsource.areas.accounts import Accounts


class Login(BaseModel):
    name: str
    password: str = Field(repr=False, max_length=1000)


class SessionView(BaseModel):
    user: UserView | None
    needs_setup: bool  # there is no administrator yet
    version: str


def session_router(accounts: Accounts, addresses: Addresses, version: str) -> APIRouter:
    router = APIRouter(prefix="/session")

    @router.get("")
    async def current_session(request: Request) -> SessionView:
        token = session_token(request)
        user = await accounts.by_session(token) if token else None
        return SessionView(
            user=view(user, addresses.of(request)) if user else None,
            needs_setup=user is None and await accounts.needs_setup(),
            version=version,
        )

    @router.post("", status_code=204)
    async def log_in(request: Request, response: Response, login: Login) -> None:
        token = await accounts.log_in(login.name, login.password)
        start_session(response, token, is_secure=addresses.is_secure(request))

    @router.delete("", status_code=204)
    async def log_out(request: Request, response: Response) -> None:
        if token := session_token(request):
            await accounts.log_out(token)
        end_session(response)

    @router.post("/setup", status_code=204)
    async def set_up(request: Request, response: Response, login: Login) -> None:
        user = await accounts.set_up(login.name, login.password)
        start_session(response, await accounts.start_session(user.id), is_secure=addresses.is_secure(request))

    return router
