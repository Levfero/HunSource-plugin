from sqlalchemy.orm import Session

from hunsource.areas.cards import check
from hunsource.areas.preferences._model import Preferences
from hunsource.areas.preferences._store import PreferencesRow
from hunsource.core.db import Database
from hunsource.core.settings import parse_or_default


class PreferenceStore:
    def __init__(self, db: Database) -> None:
        self._db = db

    async def of(self, user_id: str) -> Preferences:
        def work(session: Session) -> str | None:
            row = session.get(PreferencesRow, user_id)
            return row.value if row else None

        return parse_or_default(Preferences, await self._db.run(work))

    async def save(self, user_id: str, preferences: Preferences) -> None:
        if preferences.card:
            check(preferences.card)
        row = PreferencesRow(user_id=user_id, value=preferences.model_dump_json())

        def work(session: Session) -> None:
            session.merge(row)

        await self._db.run(work)
