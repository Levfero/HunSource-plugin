import asyncio
import logging

import httpx2 as httpx
from sqlalchemy.orm import Session

from hunsource.areas.discovery import _steps
from hunsource.areas.discovery._model import Credentials, Findings, MediaRequest, Source, TrackerHit
from hunsource.areas.discovery._store import TorrentFileRow, TrackerAccountRow
from hunsource.areas.discovery.trackers import available_trackers
from hunsource.areas.discovery.trackers.base import Tracker
from hunsource.areas.engine import read_torrent
from hunsource.core.cache import Cache
from hunsource.core.db import Database, Table
from hunsource.core.errors import AppError, NotFound
from hunsource.core.log import describe

logger = logging.getLogger(__name__)

# One slow tracker must not hold up the results of the others.
_SEARCH_TIMEOUT_SECONDS = 8
_FETCH_TIMEOUT_SECONDS = 15
_OWED_TIMEOUT_SECONDS = 60
_MAX_HITS_PER_TRACKER = 40


class Discovery:
    def __init__(self, db: Database, transport: httpx.AsyncBaseTransport | None = None) -> None:
        self._db = db
        self._transport = transport
        self._trackers: dict[str, Tracker] = {}
        self._hits: Cache[tuple[str, str], list[TrackerHit]] = Cache(max_entries=1000, ttl_seconds=1800)

    async def start(self) -> None:
        def work(session: Session) -> dict[str, Credentials]:
            rows = session.query(TrackerAccountRow).all()
            return {row.tracker_id: Credentials(row.username, row.password, row.totp_secret) for row in rows}

        kinds = available_trackers()
        for tracker_id, credentials in (await self._db.run(work)).items():
            self._trackers[tracker_id] = kinds[tracker_id](credentials, self._transport)

    async def close(self) -> None:
        for tracker in self._trackers.values():
            await tracker.close()

    async def add_tracker(self, tracker_id: str, credentials: Credentials) -> None:
        """Logs in to the tracker and, on success, saves the account. Replaces any previous account."""
        kinds = available_trackers()
        kind = kinds.get(tracker_id)
        if kind is None:
            raise NotFound(f"Ismeretlen tracker: {tracker_id}. Választható: {', '.join(sorted(kinds))}")
        tracker = kind(credentials, self._transport)
        try:
            await tracker.log_in()
            await self._save(
                TrackerAccountRow(
                    tracker_id=tracker_id,
                    username=credentials.username,
                    password=credentials.password,
                    totp_secret=credentials.totp_secret,
                )
            )
        except BaseException:
            await tracker.close()
            raise
        if previous := self._trackers.pop(tracker_id, None):
            await previous.close()
        self._trackers[tracker_id] = tracker

    async def find(self, request: MediaRequest) -> Findings:
        """Asks every tracker at once; a failing tracker only loses its own results."""
        trackers = list(self._trackers.values())
        results = await asyncio.gather(*(self._find_on(tracker, request) for tracker in trackers))
        sources = [source for found, _ in results for source in found]
        problems = tuple(problem for _, problem in results if problem)
        if not trackers:
            problems = ("Nincs beállított tracker.",)
        return Findings(tuple(_steps.rank(_steps.merge_duplicates(sources))), problems)

    async def _find_on(self, tracker: Tracker, request: MediaRequest) -> tuple[list[Source], str | None]:
        try:
            async with asyncio.timeout(_SEARCH_TIMEOUT_SECONDS):
                hits = await self._hits.get(
                    (tracker.id, request.imdb_id), lambda: tracker.search(request.imdb_id)
                )
        except TimeoutError:
            return [], f"A(z) {tracker.name} nem válaszolt időben."
        except AppError as error:
            return [], str(error)
        except Exception as error:
            logger.warning("A keresés sikertelen: %s %s", tracker.id, describe(error))
            return [], f"A(z) {tracker.name} most nem érhető el."
        found = await asyncio.gather(
            *(self._source(tracker, hit, request) for hit in hits[:_MAX_HITS_PER_TRACKER])
        )
        return [source for source in found if source], None

    async def _source(self, tracker: Tracker, hit: TrackerHit, request: MediaRequest) -> Source | None:
        """The playable file of a result; one broken torrent must not spoil the other results."""
        try:
            async with asyncio.timeout(_FETCH_TIMEOUT_SECONDS):
                torrent = read_torrent(await self._torrent_data(tracker, hit))
        except Exception as error:
            logger.warning("A torrent kimarad: %s/%s %s", hit.tracker_id, hit.torrent_id, describe(error))
            return None
        file = _steps.select_file(torrent, request)
        return _steps.describe(hit, tracker.name, torrent, file) if file else None

    async def _torrent_data(self, tracker: Tracker, hit: TrackerHit) -> bytes:
        stored = await self._stored(hit.tracker_id, hit.torrent_id)
        if stored is not None:
            return stored
        data = await tracker.download(hit.download_url)
        read_torrent(data)  # do not store a broken file
        await self._save(TorrentFileRow(tracker_id=hit.tracker_id, torrent_id=hit.torrent_id, data=data))
        return data

    async def _save(self, row: Table) -> None:
        """Inserts the row, or replaces the one with the same key."""

        def work(session: Session) -> None:
            session.merge(row)

        await self._db.run(work)

    async def _stored(self, tracker_id: str, torrent_id: str) -> bytes | None:
        def work(session: Session) -> bytes | None:
            row = session.get(TorrentFileRow, (tracker_id, torrent_id))
            return row.data if row else None

        return await self._db.run(work)

    def needs_whole_torrent(self, tracker_id: str) -> bool:
        """Whether the tracker's rules require downloading the whole torrent, not just what is watched."""
        tracker = self._trackers.get(tracker_id)
        return tracker is not None and tracker.needs_whole_torrent

    async def owed_seeds(self, tracker_id: str) -> set[str]:
        """The torrents that still have to be seeded according to the tracker."""
        tracker = self._trackers.get(tracker_id)
        if tracker is None:
            raise NotFound(f"Nincs beállított fiók: {tracker_id}")
        async with asyncio.timeout(_OWED_TIMEOUT_SECONDS):
            return await tracker.owed_seeds()

    async def torrent_file(self, tracker_id: str, torrent_id: str) -> bytes:
        """The .torrent file needed for playback, already downloaded by an earlier search."""
        data = await self._stored(tracker_id, torrent_id)
        if data is None:
            raise NotFound("Ez a torrent már nem érhető el, keresd meg újra.")
        return data
