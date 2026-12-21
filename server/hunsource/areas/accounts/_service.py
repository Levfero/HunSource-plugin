import hashlib
import secrets
import uuid
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from datetime import timedelta
from typing import Literal, cast

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from hunsource.areas.accounts._pairing import Pairings
from hunsource.areas.accounts._passwords import Guesses, hash_password, matches
from hunsource.areas.accounts._store import SessionRow, UserRow
from hunsource.core.clock import utc_now
from hunsource.core.db import Database
from hunsource.core.errors import InvalidRequest, NotAllowed, NotFound

_MAX_NAME = 50
SESSION_LENGTH = timedelta(days=30)
_EXTEND_AFTER = timedelta(days=1)
type AgeLimit = Literal[6, 12, 16, 18]  # the Hungarian ratings


@dataclass(frozen=True, slots=True)
class User:
    id: str
    name: str
    # Players identify themselves with this key; it is part of the add-on's URL.
    api_key: str = field(repr=False)
    is_admin: bool = False
    can_log_in: bool = False  # has a password
    max_streams: int | None = None  # at the same time
    max_age: AgeLimit | None = None  # only gets what is known to be meant for this age too
    max_storage_gb: int | None = None  # maximum space their torrents may take on the disk
    allowed_trackers: tuple[str, ...] | None = None  # none: every configured tracker

    def allows_tracker(self, tracker_id: str) -> bool:
        return self.allowed_trackers is None or tracker_id in self.allowed_trackers


class Accounts:
    def __init__(self, db: Database) -> None:
        self._db = db
        self._guesses = Guesses()
        self.pairings = Pairings()

    async def all(self) -> list[User]:
        def work(session: Session) -> list[User]:
            return [_user(row) for row in session.scalars(select(UserRow).order_by(UserRow.name))]

        return await self._db.run(work)

    async def get(self, user_id: str) -> User:
        return await self._change(user_id, lambda _session, _row: None)

    async def by_name(self, name: str) -> User:
        for user in await self.all():
            if user.name == name.strip():
                return user
        raise NotFound("Nincs ilyen felhasználó.")

    async def create(
        self, name: str, password: str | None = None, *, is_admin: bool = False, api_key: str | None = None
    ) -> User:
        """Without a password the user can only use the add-on. `api_key` is one from an earlier server."""

        def work(session: Session) -> User:
            row = UserRow(
                id=str(uuid.uuid4()),
                name=_free_name(session, name),
                api_key=api_key or str(uuid.uuid4()),
                password_hash=hash_password(password) if password is not None else None,
                is_admin=is_admin,
            )
            session.add(row)
            return _user(row)

        return await self._db.run(work)

    async def rename(self, user_id: str, name: str) -> User:
        def change(session: Session, row: UserRow) -> None:
            if name.strip() != row.name:
                row.name = _free_name(session, name)

        return await self._change(user_id, change)

    async def set_admin(self, user_id: str, is_admin: bool) -> User:
        def change(session: Session, row: UserRow) -> None:
            if row.is_admin and not is_admin:
                _check_not_last_admin(session)
            row.is_admin = is_admin

        return await self._change(user_id, change)

    async def limit_streams(self, user_id: str, max_streams: int | None) -> User:
        def change(_: Session, row: UserRow) -> None:
            row.max_streams = max_streams

        return await self._change(user_id, change)

    async def limit_age(self, user_id: str, max_age: AgeLimit | None) -> User:
        def change(_: Session, row: UserRow) -> None:
            row.max_age = max_age

        return await self._change(user_id, change)

    async def limit_storage(self, user_id: str, max_storage_gb: int | None) -> User:
        def change(_: Session, row: UserRow) -> None:
            row.max_storage_gb = max_storage_gb

        return await self._change(user_id, change)

    async def limit_trackers(self, user_id: str, allowed_trackers: Sequence[str] | None) -> User:
        def change(_: Session, row: UserRow) -> None:
            if allowed_trackers is None:
                row.allowed_trackers = None
            else:
                unique = dict.fromkeys(tid.strip() for tid in allowed_trackers if tid.strip())
                row.allowed_trackers = ",".join(unique)

        return await self._change(user_id, change)

    async def set_password(self, user_id: str, password: str) -> User:
        """Also logs the user out everywhere."""

        def change(session: Session, row: UserRow) -> None:
            row.password_hash = hash_password(password)
            session.execute(delete(SessionRow).where(SessionRow.user_id == user_id))

        return await self._change(user_id, change)

    async def check_password(self, user: User, password: str) -> None:
        """Raises `NotAllowed` if this is not the user's password."""
        self._guesses.check(user.name)
        if not await self._db.run(lambda session: _has_password(session.get(UserRow, user.id), password)):
            self._guesses.failed(user.name)
            raise NotAllowed("Hibás jelszó.")
        self._guesses.succeeded(user.name)

    async def renew_api_key(self, user_id: str) -> User:
        """The add-ons installed with the old key stop working."""

        def change(_: Session, row: UserRow) -> None:
            row.api_key = str(uuid.uuid4())

        return await self._change(user_id, change)

    async def delete(self, user_id: str) -> None:
        def change(session: Session, row: UserRow) -> None:
            if row.is_admin:
                _check_not_last_admin(session)
            session.delete(row)

        await self._change(user_id, change)

    async def by_api_key(self, api_key: str) -> User:
        def work(session: Session) -> User | None:
            row = session.scalar(select(UserRow).where(UserRow.api_key == api_key))
            return _user(row) if row else None

        user = await self._db.run(work)
        if user is None:
            raise NotAllowed("A megadott API-kulcs érvénytelen.")
        return user

    async def needs_setup(self) -> bool:
        """Whether nobody can manage the server yet."""
        return await self._db.run(_needs_setup)

    async def set_up(self, name: str, password: str) -> User:
        """Creates the first administrator. An existing user with this name becomes one, and keeps the key."""

        def work(session: Session) -> User:
            if not _needs_setup(session):
                raise InvalidRequest("A szerver már be van állítva.")
            row = session.scalar(select(UserRow).where(UserRow.name == name.strip()))
            if row is None:
                key = str(uuid.uuid4())
                row = UserRow(
                    id=str(uuid.uuid4()),
                    name=_free_name(session, name),
                    api_key=key,
                    password_hash=None,
                    is_admin=True,
                )
                session.add(row)
            row.password_hash = hash_password(password)
            row.is_admin = True
            return _user(row)

        return await self._db.run(work)

    async def log_in(self, name: str, password: str) -> str:
        """The token of a new session."""
        name = name.strip()
        self._guesses.check(name)

        def work(session: Session) -> str | None:
            row = session.scalar(select(UserRow).where(UserRow.name == name))
            return _start_session(session, row.id) if _has_password(row, password) and row else None

        token = await self._db.run(work)
        if token is None:
            self._guesses.failed(name)
            raise NotAllowed("Hibás felhasználónév vagy jelszó.")
        self._guesses.succeeded(name)
        return token

    async def start_session(self, user_id: str) -> str:
        return await self._db.run(lambda session: _start_session(session, user_id))

    async def by_session(self, token: str) -> User | None:
        """The user who is logged in; using the session also extends it."""

        def work(session: Session) -> User | None:
            now = utc_now()
            found = session.get(SessionRow, _hash(token))
            if found is None or found.expires_at < now:
                return None
            if found.expires_at < now + SESSION_LENGTH - _EXTEND_AFTER:
                found.expires_at = now + SESSION_LENGTH
            row = session.get(UserRow, found.user_id)
            return _user(row) if row else None

        return await self._db.run(work)

    async def log_out(self, token: str) -> None:
        def work(session: Session) -> None:
            session.execute(delete(SessionRow).where(SessionRow.token_hash == _hash(token)))

        await self._db.run(work)

    async def _change(self, user_id: str, change: Callable[[Session, UserRow], None]) -> User:
        def work(session: Session) -> User:
            row = session.get(UserRow, user_id)
            if row is None:
                raise NotFound("Nincs ilyen felhasználó.")
            change(session, row)
            return _user(row)

        return await self._db.run(work)


def _user(row: UserRow) -> User:
    return User(
        id=row.id,
        name=row.name,
        api_key=row.api_key,
        is_admin=row.is_admin,
        can_log_in=row.password_hash is not None,
        max_streams=row.max_streams,
        max_age=cast("AgeLimit | None", row.max_age),
        max_storage_gb=row.max_storage_gb,
        allowed_trackers=_parse_trackers(row.allowed_trackers),
    )


def _parse_trackers(stored: str | None) -> tuple[str, ...] | None:
    if stored is None:
        return None
    return tuple(tid for tid in stored.split(",") if tid)


def _free_name(session: Session, name: str) -> str:
    name = name.strip()
    if not name or len(name) > _MAX_NAME:
        raise InvalidRequest("A felhasználónév 1–{count} karakter lehet.", count=_MAX_NAME)
    if session.scalar(select(UserRow).where(UserRow.name == name)):
        raise InvalidRequest("Ez a felhasználónév már foglalt.")
    return name


def _needs_setup(session: Session) -> bool:
    admins = select(UserRow).where(UserRow.is_admin, UserRow.password_hash.is_not(None))
    return session.scalar(admins.limit(1)) is None


def _check_not_last_admin(session: Session) -> None:
    admins = select(func.count()).where(UserRow.is_admin, UserRow.password_hash.is_not(None))
    if (session.scalar(admins) or 0) <= 1:
        raise InvalidRequest("Legalább egy rendszergazdának maradnia kell.")


def _has_password(row: UserRow | None, password: str) -> bool:
    return matches(password, row.password_hash if row else None)


def _start_session(session: Session, user_id: str) -> str:
    now = utc_now()
    session.execute(delete(SessionRow).where(SessionRow.expires_at < now))
    token = secrets.token_urlsafe(32)
    session.add(SessionRow(token_hash=_hash(token), user_id=user_id, expires_at=now + SESSION_LENGTH))
    return token


def _hash(token: str) -> str:
    """A leaked database must not let anybody in."""
    return hashlib.sha256(token.encode()).hexdigest()
