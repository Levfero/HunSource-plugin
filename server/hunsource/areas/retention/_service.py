import asyncio
import logging
import time
from collections.abc import Callable, Collection, Iterable, Mapping
from dataclasses import dataclass, replace
from datetime import datetime, timedelta
from functools import partial

from pydantic import BaseModel, ConfigDict
from sqlalchemy import delete, select, update
from sqlalchemy.orm import Session

from hunsource.areas.accounts import Accounts
from hunsource.areas.discovery import Discovery
from hunsource.areas.engine import Engine, StoredTorrent
from hunsource.areas.retention._rules import (
    Candidate,
    Policy,
    choose,
    due_at,
    is_listed_by_now,
    next_cleanup,
)
from hunsource.areas.retention._store import WatchedTorrentRow
from hunsource.core.clock import to_local, to_utc, utc_now
from hunsource.core.db import Database
from hunsource.core.errors import NeedsConfirmation, NotFound, Unavailable
from hunsource.core.log import describe
from hunsource.core.settings import SettingsStore
from hunsource.core.texts import Text

logger = logging.getLogger(__name__)

_FIRST_LOOK_SECONDS = 10 * 60  # after the start; this is also when a missed cleanup is made up for
_LOOK_SECONDS = 5 * 60  # how often to see if it is time; the computer may have been asleep
_ASK_AGAIN_SECONDS = 30 * 60  # how old an answer of a tracker may be on the page of the torrents
_UNUSED = timedelta(days=90)  # how long a .torrent file stays after it was last found or played
_NEVER = datetime.min  # noqa: DTZ901 - without a time zone, like the times from the database
# Many players close the connection when they are paused, so that looks like the end of the movie.
_PAUSE_SECONDS = 30 * 60
_NOTE_SECONDS = 10 * 60  # players send several requests a minute; noting it this often is enough


# What a tracker says has to be seeded, and for how long; `None`: it has not told.
type _Owed = Mapping[str, str | None] | None


class LastCleanup(BaseModel):
    """Outlives a restart, so that a computer turned off for the night does not skip every cleanup."""

    model_config = ConfigDict(frozen=True)

    local_time: datetime | None = None


class Quota:
    """What is left of a user's storage limit, with the disk as it was when this object was made.

    Looking at the disk takes long with hundreds of torrents, so a whole list of results shares one.
    """

    def __init__(self, left: int, needed: Callable[[str, str, int, int, int], int]) -> None:
        self._left = left
        self._needed = needed

    def fits(
        self, info_hash: str, tracker_id: str, file_index: int, file_size: int, torrent_size: int
    ) -> bool:
        """Whether playing this file stays within the limit."""
        needed = self._needed(info_hash, tracker_id, file_index, file_size, torrent_size)
        return needed == 0 or needed <= self._left


@dataclass(frozen=True, slots=True)
class KeptTorrent:
    torrent: StoredTorrent
    tracker_id: str | None
    torrent_id: str | None
    watched_at: datetime | None
    is_kept: bool  # until the user says otherwise
    heeds_owed: bool  # whether it matters if it has to be seeded; if not, `is_owed` is none
    is_owed: bool | None  # whether the tracker requires seeding it; none: not known (yet)
    time_left: str | None  # until then, in the tracker's own words
    # When it will be deleted, or if it may still be owed, the earliest it could be; none: not by its age.
    due_at: datetime | None
    started_by: str | None = None


class Retention:
    """Notes what was watched, and deletes what nobody needs any more.

    Keeps everything when in doubt: if a tracker does not say what still has to be seeded, nothing
    from that tracker is deleted.
    """

    def __init__(
        self,
        db: Database,
        settings: SettingsStore,
        discovery: Discovery,
        engine: Engine,
        accounts: Accounts,
    ) -> None:
        self._db = db
        self._discovery = discovery
        self._engine = engine
        self._accounts = accounts
        self._settings = settings
        self._noted: dict[str, datetime] = {}
        self._whole: dict[str, bool] = {}  # where it was chosen for the torrent itself
        self._owners: dict[str, str | None] = {}  # by info_hash: user who started it
        self._answers: dict[str, tuple[float, _Owed]] = {}  # by tracker: when it was asked, and what it said
        self._awaited: set[str] = set()  # would have been deleted, but somebody was watching them
        self._asking: asyncio.Task[None] | None = None

    async def start(self) -> None:
        sources = await self._sources()
        self._whole = {id: row.is_whole for id, row in sources.items() if row.is_whole is not None}
        self._owners = {id: row.started_by for id, row in sources.items()}
        self._task = asyncio.create_task(self._clean_up_daily(), name="retention")

    async def close(self) -> None:
        tasks = [self._task, *([self._asking] if self._asking else [])]
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)

    async def watched(
        self,
        info_hash: str,
        tracker_id: str,
        torrent_id: str,
        *,
        user_id: str | None = None,
        at: datetime | None = None,
    ) -> None:
        """Notes that a torrent is watched. Call it before downloading, so that no torrent lacks a source."""
        now = at or utc_now()
        noted = self._noted.get(info_hash)
        if info_hash in self._owners and noted is not None and (now - noted).total_seconds() < _NOTE_SECONDS:
            return

        def work(session: Session) -> str | None:
            if row := session.get(WatchedTorrentRow, info_hash):
                # The tracker stays the original one: the engine seeds with the .torrent file from there.
                row.watched_at = now
                row.was_listed = False  # something new may be downloaded from it now
                return row.started_by
            session.add(
                WatchedTorrentRow(
                    info_hash=info_hash,
                    tracker_id=tracker_id,
                    torrent_id=torrent_id,
                    watched_at=now,
                    started_by=user_id,
                )
            )
            return user_id

        self._owners[info_hash] = await self._db.run(work)
        self._noted[info_hash] = now

    def used_bytes(self, user_id: str) -> int:
        """How many bytes on the disk count against this user's storage quota."""
        return sum(
            _counted_bytes(torrent)
            for torrent in self._engine.torrents()
            if self._owners.get(torrent.info_hash) == user_id
        )

    def total_used_bytes(self) -> int:
        """How many bytes all torrents take on the disk."""
        return sum(torrent.size for torrent in self._engine.torrents())

    def free_space(self) -> int:
        """Free bytes left on the volume where downloads are stored."""
        return self._engine.free_space()

    async def storage_problem(self) -> Text | None:
        """Why nothing new can be downloaded, if that is so."""
        return await self._engine.storage_problem()

    def usage_by_user(self) -> dict[str, int]:
        """Counted bytes on the disk for every user who started at least one torrent."""
        totals: dict[str, int] = {}
        for torrent in self._engine.torrents():
            if owner := self._owners.get(torrent.info_hash):
                totals[owner] = totals.get(owner, 0) + _counted_bytes(torrent)
        return totals

    def _needed_bytes(
        self,
        on_disk: Mapping[str, StoredTorrent],
        info_hash: str,
        tracker_id: str,
        file_index: int,
        file_size: int,
        torrent_size: int,
    ) -> int:
        """How many extra bytes starting this playback would take against a user's quota."""
        if self._engine.has_file(info_hash, file_index, file_size):
            return 0
        if (stored := on_disk.get(info_hash)) is not None:
            if stored.is_whole:
                return 0
            return max(0, file_size - self._engine.file_done(info_hash, file_index))
        return torrent_size if self.needs_whole(info_hash, tracker_id) else file_size

    def quota(self, user_id: str, max_storage_gb: int) -> Quota:
        stored = {torrent.info_hash: torrent for torrent in self._engine.torrents()}
        left = max_storage_gb * 1024**3 - self.used_bytes(user_id)
        return Quota(left, partial(self._needed_bytes, stored))

    async def policy(self) -> Policy:
        return await self._settings.load(Policy)

    async def set_policy(self, policy: Policy) -> None:
        """Nothing is deleted before the next cleanup, so there is time to change it back."""
        await self._settings.save(policy)
        await self._settings.save(LastCleanup(local_time=to_local(utc_now())))

    async def torrents(self) -> list[KeptTorrent]:
        """Everything on the disk, the most recently watched first."""
        sources, policy, now = await self._sources(), await self.policy(), utc_now()
        limited = await self._limited_users()
        upcoming = next_cleanup(await self._last_cleanup(), policy)  # in the past if it was missed
        found: list[KeptTorrent] = []
        for torrent in self._engine.torrents():
            row = sources.get(torrent.info_hash)
            _, owed = self._answers.get(row.tracker_id, (0, None)) if row else (0, None)
            is_owed = row.torrent_id in owed if row and owed is not None else None
            if (
                row
                and is_owed is False
                and not is_listed_by_now(row.watched_at, now, was_listed=row.was_listed)
            ):
                is_owed = None
            heeds_owed = row is None or self._discovery.heeds_owed(row.tracker_id)
            if not heeds_owed:
                is_owed = None
            has_quota = row is not None and row.started_by in limited
            due = (
                due_at(row.watched_at, policy, was_listed=row.was_listed, has_user_quota=has_quota)
                if row
                else None
            )
            if due and (is_owed is False or not heeds_owed):
                due = to_utc(max(upcoming, next_cleanup(to_local(due), policy)))
            found.append(
                KeptTorrent(
                    torrent,
                    tracker_id=row.tracker_id if row else None,
                    torrent_id=row.torrent_id if row else None,
                    watched_at=row.watched_at if row else None,
                    is_kept=row is not None and row.is_kept,
                    heeds_owed=heeds_owed,
                    is_owed=is_owed,
                    time_left=owed.get(row.torrent_id) if row and owed else None,
                    due_at=due,
                    started_by=row.started_by if row else None,
                )
            )
        self._ask_soon({kept.tracker_id for kept in found if kept.tracker_id})
        return sorted(found, key=lambda kept: kept.watched_at or _NEVER, reverse=True)

    def _ask_soon(self, tracker_ids: Iterable[str]) -> None:
        """Refreshes the old answers in the background: the page does not wait for the trackers."""
        latest = time.monotonic() - _ASK_AGAIN_SECONDS
        old = [id for id in tracker_ids if id not in self._answers or self._answers[id][0] < latest]
        if old and (self._asking is None or self._asking.done()):
            self._asking = asyncio.create_task(self._ask(old), name="owed-seeds")

    async def _ask(self, tracker_ids: Iterable[str]) -> None:
        for tracker_id in tracker_ids:
            await self._owed(tracker_id)

    async def keep(self, info_hash: str, *, is_kept: bool) -> None:
        """A kept torrent is only deleted by hand."""

        def change(row: WatchedTorrentRow) -> None:
            row.is_kept = is_kept

        await self._change(info_hash, change)

    def needs_whole(self, info_hash: str, tracker_id: str) -> bool:
        """Whether to download the whole torrent, not just what is watched."""
        chosen = self._whole.get(info_hash)
        return self._discovery.needs_whole_torrent(tracker_id) if chosen is None else chosen

    async def use_whole(self, info_hash: str, wanted: bool) -> None:
        """Takes effect at once. From now on the setting of the tracker does not count for this torrent."""

        def change(row: WatchedTorrentRow) -> None:
            row.is_whole = wanted

        await self._change(info_hash, change)
        self._whole[info_hash] = wanted
        await self._engine.use_whole(info_hash, wanted)

    async def _change(self, info_hash: str, change: Callable[[WatchedTorrentRow], None]) -> None:
        def work(session: Session) -> None:
            row = session.get(WatchedTorrentRow, info_hash)
            if row is None:
                raise NotFound("Nincs ilyen torrent.")
            change(row)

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

    async def clean_up(
        self, now: datetime | None = None, *, among: Collection[str] | None = None
    ) -> list[str]:
        """Deletes the torrents that are no longer needed, and returns their names.

        One that is being watched is deleted soon after that. `among` leaves all others alone.
        """
        now = now or utc_now()
        policy = await self.policy()
        torrents = self._engine.torrents()
        stored = sum(torrent.size for torrent in torrents)
        wanted = [torrent for torrent in torrents if among is None or torrent.info_hash in among]
        # Asking a tracker is also how we learn that something is on its list.
        possible = [replace(c, was_listed=True) for c in await self._candidates(wanted)]
        watched = {torrent.info_hash for torrent in wanted if _is_watched(torrent)}
        self._awaited |= watched & {c.info_hash for c in choose(possible, stored, now, policy)}
        candidates = [c for c in possible if c.info_hash not in watched]
        if not choose(candidates, stored, now, policy):
            return []  # only ask the trackers if there is a reason to
        owed = {tracker_id: await self._owed(tracker_id) for tracker_id in {c.tracker_id for c in candidates}}
        free = [
            candidate
            for candidate in await self._candidates(wanted)
            if candidate.info_hash not in watched
            and (still_owed := owed.get(candidate.tracker_id)) is not None
            and candidate.torrent_id not in still_owed
        ]
        removed: list[str] = []
        for candidate in choose(free, stored, now, policy):
            if await self._engine.remove(candidate.info_hash):
                await self._forget(candidate.info_hash)
                removed.append(candidate.name)
                logger.info("Törölt torrent: %s", candidate.name)
            else:  # somebody has just started to watch it
                self._awaited.add(candidate.info_hash)
        return removed

    async def clean_up_if_time(self, now: datetime | None = None) -> list[str]:
        """The daily cleanup. If the server was not running at that hour, it is made up for later.

        In between, what somebody was watching at that time is deleted when they have finished.
        """
        now = now or utc_now()
        if to_local(now) < next_cleanup(await self._last_cleanup(), await self.policy()):
            if not self._awaited:
                return []
            finished = self._awaited - {t.info_hash for t in self._engine.torrents() if _is_watched(t)}
            self._awaited -= finished
            return await self.clean_up(now, among=finished) if finished else []
        removed = await self.clean_up(now)
        keep = {(row.tracker_id, row.torrent_id) for row in (await self._sources()).values()}
        if count := await self._discovery.forget_unused(now - _UNUSED, keep=keep):
            logger.info("Törölt, rég nem használt .torrent fájlok: %d", count)
        await self._settings.save(LastCleanup(local_time=to_local(now)))
        return removed

    async def _last_cleanup(self) -> datetime:
        """In local time. A new server starts counting now: it does not have anything to make up for."""
        last = (await self._settings.load(LastCleanup)).local_time
        if last is None:
            last = to_local(utc_now())
            await self._settings.save(LastCleanup(local_time=last))
        return last

    async def _clean_up_daily(self) -> None:
        await asyncio.sleep(_FIRST_LOOK_SECONDS)
        while True:
            try:
                await self.clean_up_if_time()
            except Exception as error:
                logger.error("Sikertelen takarítás: %s", describe(error))
            await asyncio.sleep(_LOOK_SECONDS)

    async def _candidates(self, torrents: Iterable[StoredTorrent]) -> list[Candidate]:
        """What could be deleted if its time has come, and the tracker does not mind."""
        sources = await self._sources()
        limited = await self._limited_users()
        return [
            Candidate(
                torrent.info_hash,
                torrent.name,
                torrent.size,
                row.tracker_id,
                row.torrent_id,
                row.watched_at,
                row.was_listed,
                has_user_quota=row.started_by in limited,
            )
            for torrent in torrents
            if (row := sources.get(torrent.info_hash)) and not row.is_kept
        ]

    async def _limited_users(self) -> set[str]:
        return {user.id for user in await self._accounts.all() if user.max_storage_gb is not None}

    async def _owed(self, tracker_id: str) -> _Owed:
        if not self._discovery.heeds_owed(tracker_id):
            return {}
        try:
            owed = await self._discovery.owed_seeds(tracker_id)
            listed = {*owed, *await self._discovery.settled_seeds(tracker_id)}
        except Exception as error:
            logger.warning(
                "Ismeretlen seedelési kötelezettség, semmit nem törlök: %s %s", tracker_id, describe(error)
            )
            owed, listed = None, set[str]()
        self._answers[tracker_id] = (time.monotonic(), owed)

        def work(session: Session) -> None:
            session.execute(
                update(WatchedTorrentRow)
                .where(WatchedTorrentRow.tracker_id == tracker_id)
                .where(WatchedTorrentRow.torrent_id.in_(listed))
                .values(was_listed=True)
            )

        if listed:
            await self._db.run(work)
        return owed

    async def _sources(self) -> dict[str, WatchedTorrentRow]:
        """By torrent. The rows are only for reading: they do not belong to a session any more."""

        def work(session: Session) -> dict[str, WatchedTorrentRow]:
            rows = {row.info_hash: row for row in session.scalars(select(WatchedTorrentRow))}
            session.expunge_all()
            return rows

        rows = await self._db.run(work)
        for row in rows.values():
            # Where the list does not count, there is no point in waiting until it appears there.
            row.was_listed |= not self._discovery.heeds_owed(row.tracker_id)
        return rows

    async def _forget(self, info_hash: str) -> None:
        def work(session: Session) -> None:
            session.execute(delete(WatchedTorrentRow).where(WatchedTorrentRow.info_hash == info_hash))

        await self._db.run(work)
        self._noted.pop(info_hash, None)
        self._whole.pop(info_hash, None)
        self._owners.pop(info_hash, None)


def _is_watched(torrent: StoredTorrent) -> bool:
    return torrent.in_use or torrent.idle_seconds < _PAUSE_SECONDS


def _counted_bytes(torrent: StoredTorrent) -> int:
    """Whole-download torrents reserve their full size; partial ones count what is on the disk."""
    return torrent.full_size if torrent.is_whole else torrent.size
