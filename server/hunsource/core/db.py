"""SQLite access. Work runs on its own thread and in its own transaction, without blocking other requests."""

import asyncio
from collections.abc import Callable
from pathlib import Path
from typing import Any

from sqlalchemy import create_engine, event, inspect
from sqlalchemy.orm import DeclarativeBase, MappedAsDataclass, Session

from hunsource.core.migrations import MIGRATIONS


class Table(MappedAsDataclass, DeclarativeBase, kw_only=True):
    """The base of every table. The tables are in the areas' `_store.py` files."""


class Database:
    def __init__(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        self._engine = create_engine(f"sqlite:///{path}", hide_parameters=True)
        event.listen(self._engine, "connect", _configure_connection)

    def is_outdated(self) -> bool:
        """Whether `prepare` is going to change the tables of an earlier version."""
        with self._engine.connect() as connection:
            version = connection.exec_driver_sql("PRAGMA user_version").scalar_one()
            return bool(inspect(connection).get_table_names()) and version < len(MIGRATIONS)

    def copy_to(self, path: Path) -> None:
        """Writes a whole and compact copy, even while others are writing."""
        with self._engine.connect().execution_options(isolation_level="AUTOCOMMIT") as connection:
            connection.exec_driver_sql("VACUUM INTO ?", (str(path),))

    def prepare(self) -> None:
        """Creates the tables, or brings those of an earlier version up to date."""
        with self._engine.begin() as connection:
            connection.exec_driver_sql("BEGIN IMMEDIATE")  # Python would not start one for these statements
            if inspect(connection).get_table_names():
                version = connection.exec_driver_sql("PRAGMA user_version").scalar_one()
                for statements in MIGRATIONS[version:]:
                    for statement in statements:
                        connection.exec_driver_sql(statement)
            Table.metadata.create_all(connection)
            connection.exec_driver_sql(f"PRAGMA user_version = {len(MIGRATIONS)}")

    async def run[T](self, work: Callable[[Session], T]) -> T:
        """Runs the work in a transaction. `work` should return finished data, not table rows."""

        def in_transaction() -> T:
            with Session(self._engine) as session, session.begin():
                return work(session)

        return await asyncio.to_thread(in_transaction)

    async def save(self, row: Table) -> None:
        """Inserts the row, or replaces the one with the same key."""

        def work(session: Session) -> None:
            session.merge(row)

        await self.run(work)

    async def change[R: Table](self, kind: type[R], key: object, change: Callable[[R], None]) -> bool:
        """Changes the row with this key. `False`: there is none."""

        def work(session: Session) -> bool:
            row = session.get(kind, key)
            if row is not None:
                change(row)
            return row is not None

        return await self.run(work)

    def close(self) -> None:
        self._engine.dispose()


def _configure_connection(connection: Any, _record: object) -> None:
    cursor = connection.cursor()
    # By default every change waits for the disk, one after the other: a search with many results may
    # take seconds on a memory card. This way a power cut may lose the last changes, but damages nothing.
    for pragma in ("journal_mode=WAL", "synchronous=NORMAL", "foreign_keys=ON", "busy_timeout=5000"):
        cursor.execute(f"PRAGMA {pragma}")
    cursor.close()
