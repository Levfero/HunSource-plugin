"""Who is asking, and what they may do."""

from fastapi import Request, Response
from pydantic import BaseModel

from hunsource.areas.accounts import SESSION_LENGTH, Accounts, AgeLimit, User
from hunsource.core.errors import Forbidden, NotAllowed

_COOKIE = "hunsource_session"
_HEADER = "X-HunSource"


class UserView(BaseModel):
    id: str
    name: str
    is_admin: bool
    can_log_in: bool
    max_streams: int | None
    max_age: AgeLimit | None
    max_storage_gb: int | None
    used_storage_bytes: int
    allowed_trackers: list[str] | None
    uses_cloud: bool
    addon_url: str  # contains the user's key


def view(user: User, address: str, *, used_storage_bytes: int = 0) -> UserView:
    return UserView(
        id=user.id,
        name=user.name,
        is_admin=user.is_admin,
        can_log_in=user.can_log_in,
        max_streams=user.max_streams,
        max_age=user.max_age,
        max_storage_gb=user.max_storage_gb,
        used_storage_bytes=used_storage_bytes,
        allowed_trackers=list(user.allowed_trackers) if user.allowed_trackers is not None else None,
        uses_cloud=user.uses_cloud,
        addon_url=f"{address}/api/{user.api_key}/stremio/manifest.json",
    )


class Access:
    """The methods are FastAPI dependencies."""

    def __init__(self, accounts: Accounts) -> None:
        self._accounts = accounts

    async def user(self, request: Request) -> User:
        token = session_token(request)
        user = await self._accounts.by_session(token) if token else None
        if user is None:
            raise NotAllowed("Jelentkezz be.")
        return user

    async def admin(self, request: Request) -> User:
        user = await self.user(request)
        if not user.is_admin:
            raise Forbidden("Ehhez rendszergazdai jog kell.")
        return user

    async def self_or_admin(self, request: Request, user_id: str) -> User:
        """For addresses about one user. Returns the one who is asking."""
        user = await self.user(request)
        if not user.is_admin and user.id != user_id:
            raise Forbidden("Ehhez rendszergazdai jog kell.")
        return user


def session_token(request: Request) -> str | None:
    return request.cookies.get(_COOKIE)


def start_session(response: Response, token: str, *, is_secure: bool) -> None:
    response.set_cookie(
        _COOKIE,
        token,
        max_age=int(SESSION_LENGTH.total_seconds()),
        path="/web",
        secure=is_secure,
        httponly=True,
        samesite="strict",
    )


def end_session(response: Response) -> None:
    response.delete_cookie(_COOKIE, path="/web", httponly=True, samesite="strict")


def refuse_other_sites(request: Request) -> None:
    """Another page open in the same browser must not be able to change anything.

    `SameSite` is not enough: for the browser, every port of an address is the same site. But only our own
    pages can add a header of their own without the browser asking us first.
    """
    if request.method not in ("GET", "HEAD") and _HEADER not in request.headers:
        raise Forbidden("Hiányzik az {header} fejléc.", header=_HEADER)


def never_store(response: Response) -> None:
    response.headers["Cache-Control"] = "no-store"
