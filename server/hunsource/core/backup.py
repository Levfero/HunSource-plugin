"""Copies of what cannot be downloaded again: the database, the signing key and the certificates."""

import asyncio
import logging
import re
import sqlite3
import tempfile
import zipfile
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from itertools import chain, count
from pathlib import Path

from hunsource.core.clock import to_local, utc_now
from hunsource.core.config import CERTIFICATES, DATABASE, SIGNING_KEY
from hunsource.core.db import Database
from hunsource.core.errors import InvalidRequest, NotFound
from hunsource.core.migrations import MIGRATIONS
from hunsource.core.tasks import cancel, repeat

logger = logging.getLogger(__name__)

_KEPT_DAYS = 7
_FIRST_LOOK_SECONDS = 5 * 60
_LOOK_SECONDS = 3600
_EVERY = timedelta(hours=23)  # a little less than a day, so that it does not get later and later
_NAME = re.compile(r"hunsource-[\d-]+\.zip")
_FOLDER = "backups"
_EXTRAS = (SIGNING_KEY, CERTIFICATES)  # files and folders of the data folder


@dataclass(frozen=True, slots=True)
class Backup:
    name: str
    at: datetime  # with a time zone
    size: int


class Backups:
    def __init__(self, db: Database, data_dir: Path) -> None:
        self._db = db
        self._data_dir = data_dir
        self._folder = data_dir / _FOLDER
        self._making = asyncio.Lock()

    def start(self) -> None:
        work = repeat(
            self._make_if_time,
            first=_FIRST_LOOK_SECONDS,
            every=_LOOK_SECONDS,
            logger=logger,
            failure="Sikertelen biztonsági mentés",
        )
        self._task = asyncio.create_task(work, name="backups")

    async def close(self) -> None:
        await cancel(self._task)

    def all(self) -> list[Backup]:
        """The newest first."""
        files = [file for file in self._folder.glob("*.zip") if _NAME.fullmatch(file.name)]
        found = [
            Backup(file.name, datetime.fromtimestamp(file.stat().st_mtime, UTC), file.stat().st_size)
            for file in files
        ]
        return sorted(found, key=lambda backup: (backup.at, backup.name), reverse=True)

    def file(self, name: str) -> Path:
        if all(backup.name != name for backup in self.all()):
            raise NotFound("Nincs ilyen mentés.")
        return self._folder / name

    async def make(self) -> Backup:
        async with self._making:
            return await asyncio.to_thread(self.make_now)

    def make_now(self) -> Backup:
        """Safe while the server is running. Also removes the old ones."""
        self._folder.mkdir(parents=True, exist_ok=True)
        stem = f"hunsource-{to_local(utc_now()):%Y-%m-%d-%H%M%S}"
        taken = {backup.name for backup in self.all()}
        name = next(
            n for n in chain([f"{stem}.zip"], (f"{stem}-{i}.zip" for i in count(2))) if n not in taken
        )
        with tempfile.TemporaryDirectory(dir=self._folder) as folder:  # readable only for us
            copy, archive = Path(folder) / DATABASE, Path(folder) / name
            self._db.copy_to(copy)
            with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as target:
                target.write(copy, DATABASE)
                for extra in _EXTRAS:
                    for file in _files_in(self._data_dir / extra):
                        target.write(file, file.relative_to(self._data_dir).as_posix())
            archive.chmod(0o600)  # it contains the passwords of the trackers
            archive.replace(self._folder / name)
        for backup in _superfluous(self.all(), to_local(utc_now()).date()):
            (self._folder / backup.name).unlink(missing_ok=True)
        return next(backup for backup in self.all() if backup.name == name)

    async def _make_if_time(self) -> None:
        latest = next(iter(self.all()), None)
        if latest is None or datetime.now(UTC) - latest.at >= _EVERY:
            await self.make()


def _files_in(path: Path) -> list[Path]:
    """The file itself, or everything in the folder; nothing if it does not exist."""
    return [path] if path.is_file() else sorted(file for file in path.rglob("*") if file.is_file())


def _superfluous(backups: list[Backup], today: date) -> list[Backup]:
    """Everything of today stays, and the last one of each of the days before."""
    days: list[date] = []
    found: list[Backup] = []
    for backup in backups:
        day = backup.at.astimezone().date()
        if day not in days:
            days.append(day)
            is_last_of_the_day = True
        else:
            is_last_of_the_day = False
        if len(days) > _KEPT_DAYS or (day != today and not is_last_of_the_day):
            found.append(backup)
    return found


def restore(file: Path, data_dir: Path) -> None:
    """Puts back the contents of a backup, which may be given by its name. The server must not be running."""
    if not file.is_file():
        file = data_dir / _FOLDER / file.name
    database = data_dir / DATABASE
    with tempfile.TemporaryDirectory(dir=data_dir) as folder:
        unpacked = Path(folder)
        _unpack(file, unpacked)
        _check(unpacked / DATABASE)
        if database.is_file():
            _make_sure_nobody_uses(database)
            db = Database(database)
            try:
                Backups(db, data_dir).make_now()  # the way back
            finally:
                db.close()
            _make_sure_nobody_uses(database)  # also puts everything into the one file
        for extra in _EXTRAS:
            for source in _files_in(unpacked / extra):
                target = data_dir / source.relative_to(unpacked)
                target.parent.mkdir(parents=True, exist_ok=True)
                source.replace(target)
        (unpacked / DATABASE).replace(database)


def _unpack(file: Path, folder: Path) -> None:
    try:
        with zipfile.ZipFile(file) as archive:
            names = [name for name in archive.namelist() if name.partition("/")[0] in (DATABASE, *_EXTRAS)]
            if DATABASE not in names:
                raise InvalidRequest("Ez nem a HunSource mentése.")
            archive.extractall(folder, names)  # it does not leave the folder, whatever the names are
    except FileNotFoundError:
        raise NotFound("Nincs ilyen mentés.") from None
    except (zipfile.BadZipFile, OSError):
        raise InvalidRequest("A mentés sérült, nem olvasható.") from None


def _check(database: Path) -> None:
    connection = sqlite3.connect(database)
    try:
        is_whole = connection.execute("PRAGMA integrity_check").fetchone() == ("ok",)
        (version,) = connection.execute("PRAGMA user_version").fetchone()
    except sqlite3.DatabaseError:
        is_whole, version = False, 0
    finally:
        connection.close()
    if not is_whole:
        raise InvalidRequest("A mentés sérült, nem olvasható.")
    if version > len(MIGRATIONS):
        raise InvalidRequest("Ezt a mentést a HunSource egy újabb változata készítette. Előbb frissíts.")


def _make_sure_nobody_uses(database: Path) -> None:
    """SQLite only leaves its WAL mode if there is no other connection, not even from another container."""
    connection = sqlite3.connect(database, timeout=1)
    try:
        (mode,) = connection.execute("PRAGMA journal_mode=DELETE").fetchone()
    except sqlite3.OperationalError:
        mode = "locked"
    finally:
        connection.close()
    if mode != "delete":
        raise InvalidRequest("A szerver még fut. Állítsd le, és próbáld újra.")
