"""What each user has watched: to continue with the same torrent, and to know what is playing right now."""

import asyncio
import time
from collections.abc import Collection
from datetime import datetime, timedelta

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from hunsource.areas.playback._store import WatchedRow
from hunsource.core.clock import utc_now
from hunsource.core.db import Database

_KEEP = timedelta(days=180)
_NOTE_SECONDS = 10 * 60  # players send several requests a minute; noting it this often is enough
_PLAYING_SECONDS = 2 * 3600
_JUST_STARTED_SECONDS = 30
_MAX_RECENT = 20


class History:
    def __init__(self, db: Database) -> None:
        self._db = db
        # By user: torrents with the time of the last request, the most recent last.
        self._recent: dict[str, dict[str, float]] = {}
        self._noted: dict[tuple[str, str], float] = {}
        self._changed = asyncio.Condition()

    async def started(self, user_id: str, info_hash: str) -> None:
        recent = self._recent.setdefault(user_id, {})
        recent.pop(info_hash, None)
        recent[info_hash] = time.monotonic()
        while len(recent) > _MAX_RECENT:
            del recent[next(iter(recent))]
        async with self._changed:
            self._changed.notify_all()
        key = (user_id, info_hash)
        if time.monotonic() - self._noted.get(key, float("-inf")) >= _NOTE_SECONDS:
            self._noted[key] = time.monotonic()
            await self._save(user_id, info_hash, utc_now())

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

    def _latest(self, user_id: str, among: Collection[str], seconds: float) -> str | None:
        oldest = time.monotonic() - seconds
        recent = self._recent.get(user_id, {})
        return next(
            (played for played, at in reversed(recent.items()) if played in among and at >= oldest), None
        )

    async def _save(self, user_id: str, info_hash: str, now: datetime) -> None:
        def work(session: Session) -> None:
            session.merge(WatchedRow(user_id=user_id, info_hash=info_hash, watched_at=now))
            session.execute(delete(WatchedRow).where(WatchedRow.watched_at < now - _KEEP))

        await self._db.run(work)
