"""Settings that can be changed while the program is running. Each area has a model for its own."""

import logging

from pydantic import BaseModel, ValidationError
from sqlalchemy.orm import Mapped, Session, mapped_column

from hunsource.core.db import Database, Table

logger = logging.getLogger(__name__)


class SettingsRow(Table):
    __tablename__ = "settings"

    name: Mapped[str] = mapped_column(primary_key=True)
    value: Mapped[str]  # JSON


class SettingsStore:
    def __init__(self, db: Database) -> None:
        self._db = db

    async def load[M: BaseModel](self, model: type[M], *, or_default: bool = True) -> M:
        """The saved settings, or the defaults if nothing was saved.

        If they cannot be read, the defaults are used too, or `ValueError` is raised without `or_default`.
        """

        def work(session: Session) -> str | None:
            row = session.get(SettingsRow, model.__name__)
            return row.value if row else None

        value = await self._db.run(work)
        if value is not None and not or_default:
            return model.model_validate_json(value)
        return parse_or_default(model, value)

    async def save(self, settings: BaseModel) -> None:
        row = SettingsRow(name=type(settings).__name__, value=settings.model_dump_json())

        def work(session: Session) -> None:
            session.merge(row)

        await self._db.run(work)


def parse_or_default[M: BaseModel](model: type[M], value: str | None) -> M:
    """A value that can no longer be read must not stop the program."""
    if value is None:
        return model()
    try:
        return model.model_validate_json(value)
    except ValidationError:
        logger.warning("Olvashatatlan beállítás, az alapérték érvényes: %s", model.__name__)
        return model()
