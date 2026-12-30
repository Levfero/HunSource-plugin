"""What each user watches now, and what they have watched."""

import asyncio
import time
from collections.abc import Collection, Generator
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime, timedelta

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from hunsource.areas.engine import Torrent, TorrentFile
from hunsource.areas.playback._store import WatchedRow
from hunsource.core.cache import Latest
from hunsource.core.clock import utc_now
from hunsource.core.db import Database

_KEEP = timedelta(days=180)
_NOTE_SECONDS = 10 * 60  # players send several requests a minute; noting it this often is enough
_PLAYING_SECONDS = 2 * 3600
_JUST_STARTED_SECONDS = 30
# Players stop reading while their buffer is full, so a short silence is not the end.
_ACTIVE_SECONDS = 90
_MAX_REMEMBERED = 1000


@dataclass(frozen=True, slots=True)
class Viewing:
    """A user with a file that they are watching."""

    user_id: str
    info_hash: str
    file_index: int


@dataclass(slots=True)
class _Progress:
    file: TorrentFile
    torrent_name: str
    started_at: datetime
    asked_at: float  # the last time the player wanted anything
    noted_at: float = float("-inf")
    position: int = 0  # where the player reads the file
    read_bytes: int = 0
    connections: int = 0  # how many are open right now


@dataclass(frozen=True, slots=True)
class Playing:
    """What somebody is watching right now."""

    user_id: str
    file_name: str
    torrent_name: str
    started_at: datetime
    progress: float  # how far the player has read the file, from 0 to 1


@dataclass(frozen=True, slots=True)
class Watched:
    user_id: str
    file_name: str
    torrent_name: str
    watched_at: datetime


class History:
    def __init__(self, db: Database) -> None:
        self._db = db
        # The one that was asked for last is at the end.
        self._viewings: Latest[Viewing, _Progress] = Latest(_MAX_REMEMBERED)
        self._changed = asyncio.Condition()

    async def started(self, viewing: Viewing, torrent: Torrent, file: TorrentFile) -> None:
        now = time.monotonic()
        progress = self._viewings.get(viewing)
        if progress is None or now - progress.asked_at > _PLAYING_SECONDS:
            # The player may have kept its connections while it was paused, and it will close them.
            still_open = progress.connections if progress else 0
            progress = _Progress(file, torrent.name, utc_now(), now, connections=still_open)
        progress.asked_at = now
        self._viewings[viewing] = progress
        async with self._changed:
            self._changed.notify_all()
        if now - progress.noted_at >= _NOTE_SECONDS:
            progress.noted_at = now
            await self._save(viewing, progress)

    def read(self, viewing: Viewing, position: int, count: int) -> None:
        """The player has got this much, up to this position."""
        if progress := self._viewings.get(viewing):
            progress.asked_at = time.monotonic()
            progress.position = position
            progress.read_bytes += count

    def read_bytes(self, viewing: Viewing) -> int:
        """How much the player has got in all, over every connection."""
        progress = self._viewings.get(viewing)
        return progress.read_bytes if progress else 0

    def connected(self, viewing: Viewing, change: int) -> None:
        """Counts the open connections of the player: call it with 1, and at the end with -1."""
        if progress := self._viewings.get(viewing):
            progress.connections += change

    @contextmanager
    def connection(self, viewing: Viewing | None) -> Generator[None]:
        """The player has one open for this long. Only counts if somebody is watching."""
        if viewing:
            self.connected(viewing, 1)
        try:
            yield
        finally:
            if viewing:
                self.connected(viewing, -1)

    def others_open(self, viewing: Viewing) -> int:
        """How many other files the same user is reading now. The one just left does not count any more."""
        return sum(
            other.user_id == viewing.user_id and other != viewing and progress.connections > 0
            for other, progress in self._viewings.items()
        )

    def plays_another(self, user_id: str, info_hash: str) -> bool:
        """Whether a player of this user is reading something right now, but nothing from this torrent.

        What was stopped does not count: an external player may get the next subtitle before the video.
        """
        oldest = time.monotonic() - _JUST_STARTED_SECONDS
        return self._latest(user_id, {info_hash}, _PLAYING_SECONDS) is None and any(
            viewing.user_id == user_id and (progress.connections > 0 or progress.asked_at >= oldest)
            for viewing, progress in self._viewings.items()
        )

    def active(self) -> list[Playing]:
        """What is being watched now."""
        oldest = time.monotonic() - _ACTIVE_SECONDS
        return [
            Playing(
                user_id=viewing.user_id,
                file_name=progress.file.name,
                torrent_name=progress.torrent_name,
                started_at=progress.started_at,
                progress=progress.position / max(progress.file.size, 1),
            )
            for viewing, progress in self._viewings.items()
            if progress.read_bytes and (progress.asked_at >= oldest or progress.connections)
        ]

    async def now_playing(self, user_id: str, among: Collection[str], wait_seconds: float) -> str | None:
        """The one played last. Waits a little if nothing has just started: the video may be on its way."""
        if self._latest(user_id, among, _JUST_STARTED_SECONDS) is None:
            try:
                async with asyncio.timeout(wait_seconds), self._changed:
                    await self._changed.wait_for(
                        lambda: self._latest(user_id, among, _JUST_STARTED_SECONDS) is not None
                    )
            except TimeoutError:
                pass
        return self._latest(user_id, among, _PLAYING_SECONDS)

    async def last_used(self, user_id: str, among: Collection[str]) -> str | None:
        """The torrent this user watched last, even if it was months ago."""

        def work(session: Session) -> str | None:
            return session.scalar(
                select(WatchedRow.info_hash)
                .where(WatchedRow.user_id == user_id, WatchedRow.info_hash.in_(among))
                .order_by(WatchedRow.watched_at.desc())
                .limit(1)
            )

        return await self._db.run(work)

    async def recent(self, limit: int) -> list[Watched]:
        """What anybody has watched, the latest first."""

        def work(session: Session) -> list[Watched]:
            rows = session.scalars(
                select(WatchedRow)
                .where(WatchedRow.file_name != "")  # noted by an earlier version, without the file
                .order_by(WatchedRow.watched_at.desc())
                .limit(limit)
            )
            return [Watched(row.user_id, row.file_name, row.torrent_name, row.watched_at) for row in rows]

        return await self._db.run(work)

    async def last_active(self) -> dict[str, datetime]:
        """When each user watched anything last. Who is not in it has not for a long time, or never."""

        def work(session: Session) -> dict[str, datetime]:
            noted = select(WatchedRow.user_id, func.max(WatchedRow.watched_at)).group_by(WatchedRow.user_id)
            return dict(session.execute(noted).all())

        latest = await self._db.run(work)
        # Over a single connection the database only knows when it was started.
        for viewing, progress in self._viewings.items():
            asked_at = utc_now() - timedelta(seconds=time.monotonic() - progress.asked_at)
            latest[viewing.user_id] = max(asked_at, latest.get(viewing.user_id, asked_at))
        return latest

    def _latest(self, user_id: str, among: Collection[str], seconds: float) -> str | None:
        oldest = time.monotonic() - seconds
        return next(
            (
                viewing.info_hash
                for viewing, progress in reversed(self._viewings.items())
                if viewing.user_id == user_id and viewing.info_hash in among and progress.asked_at >= oldest
            ),
            None,
        )

    async def _save(self, viewing: Viewing, progress: _Progress) -> None:
        now = utc_now()
        row = WatchedRow(
            user_id=viewing.user_id,
            info_hash=viewing.info_hash,
            file_index=viewing.file_index,
            file_name=progress.file.name,
            torrent_name=progress.torrent_name,
            watched_at=now,
        )

        def work(session: Session) -> None:
            session.merge(row)
            session.execute(delete(WatchedRow).where(WatchedRow.watched_at < now - _KEEP))

        await self._db.run(work)
