import asyncio
import logging
from datetime import UTC, datetime

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from hunsource.areas.discovery import Discovery
from hunsource.areas.engine import Engine
from hunsource.areas.retention._rules import Candidate, Policy, choose
from hunsource.areas.retention._store import WatchedTorrentRow
from hunsource.core.db import Database
from hunsource.core.log import describe

logger = logging.getLogger(__name__)

_FIRST_CLEANUP_SECONDS = 10 * 60
_CLEANUP_SECONDS = 6 * 3600
_NOTE_SECONDS = 10 * 60  # players send several requests a minute; noting it this often is enough


class Retention:
    """Notes what was watched, and deletes what nobody needs any more.

    Keeps everything when in doubt: if a tracker does not say what still has to be seeded, nothing
    from that tracker is deleted.
    """

    def __init__(self, db: Database, discovery: Discovery, engine: Engine, policy: Policy) -> None:
        self._db = db
        self._discovery = discovery
        self._engine = engine
        self._policy = policy
        self._noted: dict[str, datetime] = {}

    async def start(self) -> None:
        self._task = asyncio.create_task(self._clean_up_regularly(), name="retention")

    async def close(self) -> None:
        self._task.cancel()
        await asyncio.gather(self._task, return_exceptions=True)

    async def watched(self, info_hash: str, tracker_id: str, torrent_id: str) -> None:
        """Notes that a torrent is watched. Call it before downloading, so that no torrent lacks a source."""
        now = _now()
        noted = self._noted.get(info_hash)
        if noted is not None and (now - noted).total_seconds() < _NOTE_SECONDS:
            return

        def work(session: Session) -> None:
            if row := session.get(WatchedTorrentRow, info_hash):
                # The tracker stays the original one: the engine seeds with the .torrent file from there.
                row.watched_at = now
            else:
                session.add(
                    WatchedTorrentRow(
                        info_hash=info_hash, tracker_id=tracker_id, torrent_id=torrent_id, watched_at=now
                    )
                )

        await self._db.run(work)
        self._noted[info_hash] = now

    async def clean_up(self, now: datetime | None = None) -> list[str]:
        """Deletes the torrents that are no longer needed, and returns their names."""
        now = now or _now()
        torrents = self._engine.torrents()
        stored = sum(torrent.size for torrent in torrents)
        sources = await self._sources()
        candidates = [
            Candidate(torrent.info_hash, torrent.name, torrent.size, *sources[torrent.info_hash])
            for torrent in torrents
            if not torrent.in_use and torrent.info_hash in sources
        ]
        if not choose(candidates, stored, now, self._policy):
            return []  # only ask the trackers if there is a reason to
        owed = {tracker_id: await self._owed(tracker_id) for tracker_id in {c.tracker_id for c in candidates}}
        free = [
            candidate
            for candidate in candidates
            if (still_owed := owed[candidate.tracker_id]) is not None
            and candidate.torrent_id not in still_owed
        ]
        removed: list[str] = []
        for candidate in choose(free, stored, now, self._policy):
            if await self._engine.remove(candidate.info_hash):
                await self._forget(candidate.info_hash)
                removed.append(candidate.name)
                logger.info("Törölt torrent: %s", candidate.name)
        return removed

    async def _clean_up_regularly(self) -> None:
        await asyncio.sleep(_FIRST_CLEANUP_SECONDS)
        while True:
            try:
                await self.clean_up()
            except Exception as error:
                logger.error("Sikertelen takarítás: %s", describe(error))
            await asyncio.sleep(_CLEANUP_SECONDS)

    async def _owed(self, tracker_id: str) -> set[str] | None:
        try:
            return await self._discovery.owed_seeds(tracker_id)
        except Exception as error:
            logger.warning(
                "Ismeretlen seedelési kötelezettség, semmit nem törlök: %s %s", tracker_id, describe(error)
            )
            return None

    async def _sources(self) -> dict[str, tuple[str, str, datetime]]:
        def work(session: Session) -> dict[str, tuple[str, str, datetime]]:
            rows = session.scalars(select(WatchedTorrentRow))
            return {row.info_hash: (row.tracker_id, row.torrent_id, row.watched_at) for row in rows}

        return await self._db.run(work)

    async def _forget(self, info_hash: str) -> None:
        def work(session: Session) -> None:
            session.execute(delete(WatchedTorrentRow).where(WatchedTorrentRow.info_hash == info_hash))

        await self._db.run(work)
        self._noted.pop(info_hash, None)


def _now() -> datetime:
    return datetime.now(UTC).replace(tzinfo=None)
