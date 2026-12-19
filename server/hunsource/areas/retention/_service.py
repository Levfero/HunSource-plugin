import asyncio
import logging
from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from hunsource.areas.discovery import Discovery
from hunsource.areas.engine import Engine, StoredTorrent
from hunsource.areas.retention._rules import Candidate, Policy, choose
from hunsource.areas.retention._store import WatchedTorrentRow
from hunsource.core.clock import utc_now
from hunsource.core.db import Database
from hunsource.core.errors import NeedsConfirmation, NotFound, Unavailable
from hunsource.core.log import describe
from hunsource.core.settings import SettingsStore

logger = logging.getLogger(__name__)

_FIRST_CLEANUP_SECONDS = 10 * 60
_CLEANUP_SECONDS = 6 * 3600
_NOTE_SECONDS = 10 * 60  # players send several requests a minute; noting it this often is enough


@dataclass(frozen=True, slots=True)
class KeptTorrent:
    torrent: StoredTorrent
    tracker_id: str | None
    watched_at: datetime | None
    is_kept: bool  # until the user says otherwise


class Retention:
    """Notes what was watched, and deletes what nobody needs any more.

    Keeps everything when in doubt: if a tracker does not say what still has to be seeded, nothing
    from that tracker is deleted.
    """

    def __init__(self, db: Database, settings: SettingsStore, discovery: Discovery, engine: Engine) -> None:
        self._db = db
        self._discovery = discovery
        self._engine = engine
        self._settings = settings
        self._noted: dict[str, datetime] = {}

    async def start(self) -> None:
        self._task = asyncio.create_task(self._clean_up_regularly(), name="retention")

    async def close(self) -> None:
        self._task.cancel()
        await asyncio.gather(self._task, return_exceptions=True)

    async def watched(
        self, info_hash: str, tracker_id: str, torrent_id: str, *, at: datetime | None = None
    ) -> None:
        """Notes that a torrent is watched. Call it before downloading, so that no torrent lacks a source."""
        now = at or utc_now()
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

    async def policy(self) -> Policy:
        return await self._settings.load(Policy)

    async def set_policy(self, policy: Policy) -> None:
        await self._settings.save(policy)

    async def torrents(self) -> list[KeptTorrent]:
        """Everything on the disk, the most recently watched first."""
        sources = await self._sources()
        found: list[KeptTorrent] = []
        for torrent in self._engine.torrents():
            row = sources.get(torrent.info_hash)
            found.append(
                KeptTorrent(
                    torrent,
                    tracker_id=row.tracker_id if row else None,
                    watched_at=row.watched_at if row else None,
                    is_kept=row is not None and row.is_kept,
                )
            )
        return sorted(found, key=lambda kept: kept.watched_at or datetime.min, reverse=True)

    async def keep(self, info_hash: str, *, is_kept: bool) -> None:
        """A kept torrent is only deleted by hand."""

        def work(session: Session) -> None:
            row = session.get(WatchedTorrentRow, info_hash)
            if row is None:
                raise NotFound("Nincs ilyen torrent.")
            row.is_kept = is_kept

        await self._db.run(work)

    async def delete(self, info_hash: str, *, confirmed: bool) -> None:
        """Deletes a torrent at the user's request. Has to be confirmed if it may still have to be seeded."""
        if all(torrent.info_hash != info_hash for torrent in self._engine.torrents()):
            raise NotFound("Nincs ilyen torrent.")
        row = (await self._sources()).get(info_hash)
        if not confirmed:
            owed = await self._owed(row.tracker_id) if row else None
            if row is None or owed is None:
                raise NeedsConfirmation("Nem deríthető ki, hogy kell-e még seedelni.")
            if row.torrent_id in owed:
                raise NeedsConfirmation("A tracker szerint ezt még seedelni kell.")
        if not await self._engine.remove(info_hash):
            raise Unavailable(
                "Ezt a torrentet most nézi valaki, vagy épp az imént nézte. Próbáld egy perc múlva."
            )
        await self._forget(info_hash)
        logger.info("Kézzel törölt torrent: %s", info_hash)

    async def clean_up(self, now: datetime | None = None) -> list[str]:
        """Deletes the torrents that are no longer needed, and returns their names."""
        now = now or utc_now()
        policy = await self.policy()
        torrents = self._engine.torrents()
        stored = sum(torrent.size for torrent in torrents)
        sources = await self._sources()
        candidates = [
            Candidate(
                torrent.info_hash, torrent.name, torrent.size, row.tracker_id, row.torrent_id, row.watched_at
            )
            for torrent in torrents
            if not torrent.in_use and (row := sources.get(torrent.info_hash)) and not row.is_kept
        ]
        if not choose(candidates, stored, now, policy):
            return []  # only ask the trackers if there is a reason to
        owed = {tracker_id: await self._owed(tracker_id) for tracker_id in {c.tracker_id for c in candidates}}
        free = [
            candidate
            for candidate in candidates
            if (still_owed := owed[candidate.tracker_id]) is not None
            and candidate.torrent_id not in still_owed
        ]
        removed: list[str] = []
        for candidate in choose(free, stored, now, policy):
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

    async def _sources(self) -> dict[str, WatchedTorrentRow]:
        """By torrent. The rows are only for reading: they do not belong to a session any more."""

        def work(session: Session) -> dict[str, WatchedTorrentRow]:
            rows = {row.info_hash: row for row in session.scalars(select(WatchedTorrentRow))}
            session.expunge_all()
            return rows

        return await self._db.run(work)

    async def _forget(self, info_hash: str) -> None:
        def work(session: Session) -> None:
            session.execute(delete(WatchedTorrentRow).where(WatchedTorrentRow.info_hash == info_hash))

        await self._db.run(work)
        self._noted.pop(info_hash, None)
