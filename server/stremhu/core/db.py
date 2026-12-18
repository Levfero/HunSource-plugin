"""SQLite-hozzáférés. A munka saját szálon, saját tranzakcióban fut, így nem tartja fel a többi kérést."""

import asyncio
from collections.abc import Callable
from pathlib import Path
from typing import Any

from sqlalchemy import create_engine, event
from sqlalchemy.orm import DeclarativeBase, MappedAsDataclass, Session


class Table(MappedAsDataclass, DeclarativeBase, kw_only=True):
    """Minden tábla őse. A táblák a területek `_store.py` fájljaiban vannak."""


class Database:
    def __init__(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        self._engine = create_engine(f"sqlite:///{path}", hide_parameters=True)
        event.listen(self._engine, "connect", _configure_connection)

    def create_tables(self) -> None:
        Table.metadata.create_all(self._engine)

    async def run[T](self, work: Callable[[Session], T]) -> T:
        """Lefuttatja a munkát egy tranzakcióban. A `work` kész adatot adjon vissza, ne táblasort."""

        def in_transaction() -> T:
            with Session(self._engine) as session, session.begin():
                return work(session)

        return await asyncio.to_thread(in_transaction)

    def close(self) -> None:
        self._engine.dispose()


def _configure_connection(connection: Any, _record: object) -> None:
    cursor = connection.cursor()
    for pragma in ("journal_mode=WAL", "foreign_keys=ON", "busy_timeout=5000"):
        cursor.execute(f"PRAGMA {pragma}")
    cursor.close()
