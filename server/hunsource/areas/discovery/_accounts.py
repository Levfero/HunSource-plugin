"""The trackers that the program knows, with the accounts that it uses on them."""

from collections.abc import Callable, Collection

import httpx2 as httpx
from sqlalchemy import delete
from sqlalchemy.orm import Session

from hunsource.areas.discovery._model import Credentials, TrackerState
from hunsource.areas.discovery._store import TrackerAccountRow
from hunsource.areas.discovery.trackers import available_trackers
from hunsource.areas.discovery.trackers.base import Tracker
from hunsource.core.db import Database
from hunsource.core.errors import InvalidRequest, NotFound, Unavailable
from hunsource.core.texts import Text


class TrackerAccounts:
    def __init__(self, db: Database, transport: httpx.AsyncBaseTransport | None) -> None:
        self._db = db
        self._transport = transport
        self._trackers: dict[str, Tracker] = {}
        self._whole: dict[str, bool | None] = {}  # by tracker: what the administrator has chosen
        self._heedless: set[str] = set()  # trackers whose list of what has to be seeded does not count
        self._problems: dict[str, Text] = {}  # by tracker: why the last search failed

    async def start(self) -> None:
        def work(session: Session) -> dict[str, Credentials]:
            rows = session.query(TrackerAccountRow).all()
            self._whole = {row.tracker_id: row.whole_torrents for row in rows}
            self._heedless = {row.tracker_id for row in rows if not row.heeds_owed}
            return {
                row.tracker_id: Credentials(
                    row.username, row.password, row.totp_secret, row.cookie, row.user_agent
                )
                for row in rows
            }

        kinds = available_trackers()
        for tracker_id, credentials in (await self._db.run(work)).items():
            self._trackers[tracker_id] = kinds[tracker_id](credentials, self._transport)

    async def close(self) -> None:
        for tracker in self._trackers.values():
            await self._save_new_cookie(tracker)
            await tracker.close()

    def find(self, tracker_id: str) -> Tracker | None:
        """None if it has no account."""
        return self._trackers.get(tracker_id)

    def get(self, tracker_id: str) -> Tracker:
        if (tracker := self.find(tracker_id)) is None:
            raise _no_account(tracker_id)
        return tracker

    def among(self, allowed: Collection[str] | None = None) -> list[Tracker]:
        """The ones with an account that a user may use; `None` allows all of them."""
        return [t for t in self._trackers.values() if allowed is None or t.id in allowed]

    async def add(self, tracker_id: str, credentials: Credentials) -> None:
        """Logs in to the tracker and, on success, saves the account. Replaces any previous account."""
        kind = available_trackers().get(tracker_id)
        if kind is None:
            raise NotFound("Ismeretlen tracker: {tracker}", tracker=tracker_id)
        if not credentials.password and not kind.needs_cookie:
            raise InvalidRequest("Add meg a jelszót is.")
        tracker = kind(credentials, self._transport)
        try:
            try:
                await tracker.log_in()
            except httpx.HTTPError:
                raise Unavailable("A(z) {tracker} most nem érhető el.", tracker=kind.name) from None
            await self.save(tracker_id, credentials)
        except BaseException:
            await tracker.close()
            raise
        if previous := self._trackers.pop(tracker_id, None):
            await previous.close()
        self._trackers[tracker_id] = tracker
        self._problems.pop(tracker_id, None)

    async def save(
        self, tracker_id: str, credentials: Credentials, *, whole_torrents: bool | None = None
    ) -> None:
        """Stores the account without trying it; it is used from the next start."""
        if whole_torrents is not None:
            self._whole[tracker_id] = whole_torrents
        await self._db.save(
            TrackerAccountRow(
                tracker_id=tracker_id,
                username=credentials.username,
                password=credentials.password,
                totp_secret=credentials.totp_secret,
                cookie=credentials.cookie,
                user_agent=credentials.user_agent,
                # A new password must not change these.
                whole_torrents=self._whole.get(tracker_id),
                heeds_owed=self.heeds_owed(tracker_id),
            )
        )

    async def remove(self, tracker_id: str) -> None:
        """Forgets the account. What was downloaded from there stays, because it has to be seeded."""
        tracker = self.get(tracker_id)
        del self._trackers[tracker_id]
        self._problems.pop(tracker_id, None)
        self._whole.pop(tracker_id, None)
        self._heedless.discard(tracker_id)

        def work(session: Session) -> None:
            session.execute(delete(TrackerAccountRow).where(TrackerAccountRow.tracker_id == tracker_id))

        await self._db.run(work)
        await tracker.close()

    def states(self) -> list[TrackerState]:
        """Every tracker the program knows, with or without an account."""
        states: list[TrackerState] = []
        for kind in sorted(available_trackers().values(), key=lambda kind: kind.name.lower()):
            tracker = self.find(kind.id)
            states.append(
                TrackerState(
                    kind.id,
                    kind.name,
                    kind.has_two_factor,
                    username=tracker.username if tracker else None,
                    problem=self._problems.get(kind.id),
                    whole_torrents=self.needs_whole(kind.id),
                    must_be_whole=kind.needs_whole_torrent,
                    heeds_owed=self.heeds_owed(kind.id),
                    needs_cookie=kind.needs_cookie,
                    site=kind.base_url,
                )
            )
        return states

    async def searched(self, tracker: Tracker, problem: Text | None) -> None:
        """Notes how a search ended, and the cookie that the site may have given meanwhile."""
        if problem:
            self._problems[tracker.id] = problem
        else:
            self._problems.pop(tracker.id, None)
        await self._save_new_cookie(tracker)

    async def _save_new_cookie(self, tracker: Tracker) -> None:
        if tracker.has_new_cookie and self.find(tracker.id) is tracker:
            tracker.has_new_cookie = False
            await self.save(tracker.id, tracker.credentials)

    def needs_whole(self, tracker_id: str) -> bool:
        """Whether to download whole torrents, not just what is watched."""
        chosen = self._whole.get(tracker_id)
        tracker = self.find(tracker_id)
        return chosen if chosen is not None else tracker is not None and tracker.needs_whole_torrent

    async def use_whole(self, tracker_id: str, wanted: bool) -> None:
        """Applies to a torrent from the next time it is opened. Nothing is deleted if it is turned off."""

        def change(row: TrackerAccountRow) -> None:
            row.whole_torrents = wanted

        await self._change(tracker_id, change)
        self._whole[tracker_id] = wanted

    def heeds_owed(self, tracker_id: str) -> bool:
        """Whether what the tracker wants to have seeded must not be deleted."""
        return tracker_id not in self._heedless

    async def set_heeds_owed(self, tracker_id: str, heeds: bool) -> None:
        def change(row: TrackerAccountRow) -> None:
            row.heeds_owed = heeds

        await self._change(tracker_id, change)
        (self._heedless.discard if heeds else self._heedless.add)(tracker_id)

    async def _change(self, tracker_id: str, change: Callable[[TrackerAccountRow], None]) -> None:
        if not await self._db.change(TrackerAccountRow, tracker_id, change):
            raise _no_account(tracker_id)


def _no_account(tracker_id: str) -> NotFound:
    return NotFound("Nincs beállított fiók: {tracker}", tracker=tracker_id)
