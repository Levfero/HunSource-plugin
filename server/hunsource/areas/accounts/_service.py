import uuid
from dataclasses import dataclass, field

from sqlalchemy import select
from sqlalchemy.orm import Session

from hunsource.areas.accounts._store import UserRow
from hunsource.core.db import Database
from hunsource.core.errors import InvalidRequest, NotAllowed


@dataclass(frozen=True, slots=True)
class User:
    id: str
    name: str
    # Players identify themselves with this key; it is part of the add-on's URL.
    api_key: str = field(repr=False)


class Accounts:
    def __init__(self, db: Database) -> None:
        self._db = db

    async def create(self, name: str) -> User:
        name = name.strip()
        if not name:
            raise InvalidRequest("A felhasználónév nem lehet üres.")

        def work(session: Session) -> User:
            if session.scalar(select(UserRow).where(UserRow.name == name)):
                raise InvalidRequest("Ez a felhasználónév már foglalt.")
            row = UserRow(id=str(uuid.uuid4()), name=name, api_key=str(uuid.uuid4()))
            session.add(row)
            return _user(row)

        return await self._db.run(work)

    async def by_api_key(self, api_key: str) -> User:
        def work(session: Session) -> User | None:
            row = session.scalar(select(UserRow).where(UserRow.api_key == api_key))
            return _user(row) if row else None

        user = await self._db.run(work)
        if user is None:
            raise NotAllowed("A megadott API-kulcs érvénytelen.")
        return user


def _user(row: UserRow) -> User:
    return User(id=row.id, name=row.name, api_key=row.api_key)
