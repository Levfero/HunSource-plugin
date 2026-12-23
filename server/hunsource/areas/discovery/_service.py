import asyncio
import logging
import time
from collections import Counter
from collections.abc import Callable, Collection
from dataclasses import replace
from datetime import datetime, timedelta

import httpx2 as httpx
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from hunsource.areas.discovery import _journal, _steps
from hunsource.areas.discovery._model import (
    Credentials,
    Findings,
    Listing,
    Query,
    Source,
    TrackerHit,
    TrackerState,
)
from hunsource.areas.discovery._names import parse_quality
from hunsource.areas.discovery._picking import largest_video, list_episodes, may_contain, pick_file
from hunsource.areas.discovery._store import TorrentFileRow, TrackerAccountRow, TracksRow
from hunsource.areas.discovery._subtitles import find_subtitles
from hunsource.areas.discovery._titles import is_about, plain, queries
from hunsource.areas.discovery._tracks import Tracks, parse_tracks
from hunsource.areas.discovery.trackers import available_trackers
from hunsource.areas.discovery.trackers.base import Tracker
from hunsource.areas.engine import Torrent, TorrentFile, read_torrent
from hunsource.areas.metadata import Episode, Media, MediaId, Metadata
from hunsource.core.cache import Cache
from hunsource.core.clock import utc_now
from hunsource.core.db import Database, Table
from hunsource.core.errors import AppError, InvalidRequest, NotFound, Unavailable
from hunsource.core.log import describe
from hunsource.core.texts import Text

logger = logging.getLogger(__name__)

# One slow tracker must not hold up the results of the others.
_SEARCH_TIMEOUT_SECONDS = 8
_FETCH_TIMEOUT_SECONDS = 15
_OWED_TIMEOUT_SECONDS = 60
_IDENTIFY_TIMEOUT_SECONDS = 10
_NUMBERS_TIMEOUT_SECONDS = 5
_NAME_SEARCH_TIMEOUT_SECONDS = 20
_MAX_HITS_PER_TRACKER = 40
_MAX_LISTED = 40
_MAX_REMEMBERED_HITS = 2000
# The details page is only asked for the results that the viewer is likely to see.
_DESCRIBED_SOURCES = 10
_TRACKS_TIMEOUT_SECONDS = 2
_NO_ANSWER = Text("A katalógusok most nem válaszolnak, próbáld újra.")


class Discovery:
    def __init__(
        self, db: Database, metadata: Metadata, transport: httpx.AsyncBaseTransport | None = None
    ) -> None:
        self._db = db
        self._metadata = metadata
        self._transport = transport
        self._trackers: dict[str, Tracker] = {}
        self._whole: dict[str, bool | None] = {}  # by tracker: what the administrator has chosen
        self._heedless: set[str] = set()  # trackers whose list of what has to be seeded does not count
        self._problems: dict[str, Text] = {}  # by tracker: why the last search failed
        self._findings: Cache[tuple[MediaId, frozenset[str] | None], Findings] = Cache(
            max_entries=100, ttl_seconds=60
        )
        self._hits: Cache[tuple[str, Query], list[TrackerHit]] = Cache(
            max_entries=1000, ttl_seconds=1800, stale_seconds=24 * 3600
        )
        self._listings: Cache[tuple[str, frozenset[str] | None], list[Listing]] = Cache(
            max_entries=50, ttl_seconds=300
        )
        self._listed: dict[tuple[str, str], TrackerHit] = {}
        self._background: set[asyncio.Task[Tracks | None]] = set()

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
        for task in self._background:
            task.cancel()
        await asyncio.gather(*self._background, return_exceptions=True)
        for tracker in self._trackers.values():
            await self._save_new_cookie(tracker)
            await tracker.close()

    async def add_tracker(self, tracker_id: str, credentials: Credentials) -> None:
        """Logs in to the tracker and, on success, saves the account. Replaces any previous account."""
        kinds = available_trackers()
        kind = kinds.get(tracker_id)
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
            await self.save_account(tracker_id, credentials)
        except BaseException:
            await tracker.close()
            raise
        if previous := self._trackers.pop(tracker_id, None):
            await previous.close()
        self._trackers[tracker_id] = tracker

        self._problems.pop(tracker_id, None)

    async def save_account(
        self, tracker_id: str, credentials: Credentials, *, whole_torrents: bool | None = None
    ) -> None:
        """Stores the account without trying it; it is used from the next start."""
        if whole_torrents is not None:
            self._whole[tracker_id] = whole_torrents
        await self._save(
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

    async def remove_tracker(self, tracker_id: str) -> None:
        """Forgets the account. What was downloaded from there stays, because it has to be seeded."""
        tracker = self._trackers.pop(tracker_id, None)
        if tracker is None:
            raise NotFound("Nincs beállított fiók: {tracker}", tracker=tracker_id)
        self._problems.pop(tracker_id, None)
        self._whole.pop(tracker_id, None)
        self._heedless.discard(tracker_id)

        def work(session: Session) -> None:
            session.execute(delete(TrackerAccountRow).where(TrackerAccountRow.tracker_id == tracker_id))

        await self._db.run(work)
        await tracker.close()

    def trackers(self) -> list[TrackerState]:
        """Every tracker the program knows, with or without an account."""
        states: list[TrackerState] = []
        for kind in sorted(available_trackers().values(), key=lambda kind: kind.name.lower()):
            tracker = self._trackers.get(kind.id)
            username = tracker.username if tracker else None
            problem = self._problems.get(kind.id)
            states.append(
                TrackerState(
                    kind.id,
                    kind.name,
                    kind.has_two_factor,
                    username,
                    problem,
                    whole_torrents=self.needs_whole_torrent(kind.id),
                    must_be_whole=kind.needs_whole_torrent,
                    heeds_owed=self.heeds_owed(kind.id),
                    needs_cookie=kind.needs_cookie,
                    site=kind.base_url,
                )
            )
        return states

    async def search(
        self, text: str, *, series: bool, allowed_trackers: Collection[str] | None = None
    ) -> list[Listing]:
        """The torrents with this name, the ones with the most seeders first."""
        # Players ask for the movies and the series separately, at the same time.
        words = plain(text)
        allowed = frozenset(allowed_trackers) if allowed_trackers is not None else None
        found = await self._listings.get(
            (words, allowed), lambda: self._list(Query(words, by_name=True), allowed)
        )
        return [listing for listing in found if bool(listing.episodes) == series]

    async def _list(self, query: Query, allowed: frozenset[str] | None) -> list[Listing]:
        trackers = self._allowed_trackers(allowed)
        if not trackers:
            return []
        hits, _ = await self._search([(tracker, query) for tracker in trackers], f"név szerint: {query.text}")
        hits.sort(key=lambda hit: hit.seeders, reverse=True)
        found = await asyncio.gather(*(self._listing(hit) for hit in hits[:_MAX_LISTED]))
        return [listing for listing in found if listing]

    async def _listing(self, hit: TrackerHit) -> Listing | None:
        torrent = await self._fetch(hit)
        if torrent is None or largest_video(torrent) is None:
            return None
        self._listed.pop((hit.tracker_id, hit.torrent_id), None)
        self._listed[hit.tracker_id, hit.torrent_id] = hit
        while len(self._listed) > _MAX_REMEMBERED_HITS:
            del self._listed[next(iter(self._listed))]
        return self._describe_listing(hit, torrent)

    def _describe_listing(self, hit: TrackerHit, torrent: Torrent) -> Listing:
        return Listing(
            tracker_id=hit.tracker_id,
            torrent_id=hit.torrent_id,
            tracker=available_trackers()[hit.tracker_id].name,
            name=torrent.name,
            imdb_id=hit.imdb_id,
            seeders=hit.seeders,
            size=sum(file.size for file in torrent.files),
            episodes=list_episodes(torrent),
            info_hash=torrent.info_hash,
            audio=parse_quality(torrent.name, hungarian=hit.hungarian).audio,
            created_at=torrent.created_at,
        )

    async def releases(
        self,
        media_id: MediaId,
        *,
        season: int | None,
        episode: int | None,
        allowed_trackers: Collection[str] | None = None,
    ) -> list[Listing]:
        """Every torrent of a movie or a series, for programs that choose by themselves.

        With a season or an episode, only those that contain it, under any of its numbers.
        """
        allowed = frozenset(allowed_trackers) if allowed_trackers is not None else None
        trackers = self._allowed_trackers(allowed)
        if not trackers:
            return []
        if season is not None:
            media_id = replace(media_id, season=season, episode=episode or 1)
        media = await self._with_numbers(await self._metadata.identify(media_id))
        searches = [(tracker, Query(id)) for id in media.imdb_ids for tracker in trackers]
        about = _journal.asked(media_id)
        hits, _ = await self._search(searches, about, fresh=True)
        if not hits:
            media = await self._metadata.add_title(media)
            hits = await self._hits_by_name(media, trackers, about)
        likely = _likely(hits, media, whole_season=episode is None)
        found = await asyncio.gather(*(self._release(hit, media, season, episode) for hit in likely))
        return [listing for listing in found if listing]

    async def _hits_by_name(self, media: Media, trackers: list[Tracker], about: str) -> list[TrackerHit]:
        for text in queries(media):
            query = Query(text, by_name=True)
            searches = [(tracker, query) for tracker in trackers]
            hits, _ = await self._search(searches, f"{about}, név szerint: {text}")
            if hits:
                return hits
        return []

    async def _release(
        self, hit: TrackerHit, media: Media, season: int | None, episode: int | None
    ) -> Listing | None:
        torrent = await self._fetch(hit)
        if torrent is None or (hit.imdb_id not in media.imdb_ids and not is_about(torrent.name, media)):
            return None
        listing = self._describe_listing(hit, torrent)
        if season is None or (episode is None and listing.contains(season, None)):
            return listing
        return listing if episode is not None and pick_file(torrent, media) else None

    async def listing(self, tracker_id: str, torrent_id: str) -> Listing:
        """A torrent that an earlier search has found."""
        hit, torrent = await self._listed_torrent(tracker_id, torrent_id)
        return self._describe_listing(hit, torrent)

    async def find_listed(self, tracker_id: str, torrent_id: str, file_index: int | None) -> Findings:
        """The chosen file of such a torrent, or its largest video."""
        hit, torrent = await self._listed_torrent(tracker_id, torrent_id)
        if file_index is None:
            file = largest_video(torrent)
        else:
            file = next((file for file in torrent.files if file.index == file_index), None)
        if file is None:
            raise NotFound("A torrentben nincs ilyen fájl.")
        episodes = (Episode(e.season, e.number) for e in list_episodes(torrent) if e.file == file)
        source = self._describe(hit, torrent, file, Media((), episodes=tuple(episodes)))
        return Findings(tuple(await self._with_tracks([source])), ())

    async def _listed_torrent(self, tracker_id: str, torrent_id: str) -> tuple[TrackerHit, Torrent]:
        data, imdb_id = await self._stored_entry(tracker_id, torrent_id)
        if data is None:
            raise NotFound("Ez a torrent már nem érhető el, keresd meg újra.")
        torrent = read_torrent(data)
        if tracker_id not in available_trackers():
            raise NotFound("Ismeretlen tracker: {tracker}", tracker=tracker_id)
        unknown = TrackerHit(tracker_id, torrent_id, "", imdb_id, 0, hungarian=False, resolution=None)
        hit = self._listed.get((tracker_id, torrent_id))
        if hit is None:
            return unknown, torrent
        return (replace(hit, imdb_id=hit.imdb_id or imdb_id), torrent)

    async def find(
        self,
        media_id: MediaId,
        *,
        max_age: int | None,
        allowed_trackers: Collection[str] | None = None,
    ) -> Findings:
        """Every playable source; for a user with an age limit, only if it is meant for that age."""
        logger.info("Kérés: %s", _journal.asked(media_id))
        if max_age is not None:
            try:
                async with asyncio.timeout(_IDENTIFY_TIMEOUT_SECONDS):
                    await self._metadata.check_age(media_id, max_age)
            except AppError as error:
                logger.info("Találat: %s: %s", _journal.asked(media_id), error.text)
                return Findings((), (error.text,))
            except TimeoutError:
                return Findings((), (_NO_ANSWER,))
        allowed = frozenset(allowed_trackers) if allowed_trackers is not None else None
        # Players ask for the streams and the subtitles separately, at about the same time.
        return await self._findings.get(
            (media_id, allowed),
            lambda: self._find_and_tell(media_id, allowed),
            keep=lambda findings: not findings.problems,
        )

    async def _find_and_tell(self, media_id: MediaId, allowed: frozenset[str] | None) -> Findings:
        started = time.monotonic()
        findings = await self._find(media_id, allowed)
        seconds = time.monotonic() - started
        logger.info("Találat: %s: %s (%.1f s)", _journal.asked(media_id), _journal.result(findings), seconds)
        return findings

    async def _find(self, media_id: MediaId, allowed: frozenset[str] | None) -> Findings:
        if not self._trackers:
            return Findings((), (Text("Nincs beállított tracker."),))
        trackers = self._allowed_trackers(allowed)
        if not trackers:
            return Findings((), (Text("Nincs engedélyezett tracker a fiókodhoz."),))
        try:
            async with asyncio.timeout(_IDENTIFY_TIMEOUT_SECONDS):
                media = await self._metadata.identify(media_id)
        except NotFound as error:
            return Findings((), (error.text,))
        except TimeoutError:
            return Findings((), (_NO_ANSWER,))
        searches = [(tracker, Query(id)) for id in media.imdb_ids for tracker in trackers]
        expired = [(t, query) for t, query in searches if self._hits.is_expired((t.id, query))]
        about = _journal.asked(media_id)
        (hits, problems), media = await asyncio.gather(
            self._search(searches, about), self._with_numbers(media)
        )
        logger.info(
            "Értelmezés: %s → %s", about, _journal.understood(media, self._metadata.known_title(media))
        )
        sources = await self._sources(hits, media)
        if not sources and expired:  # the stored results may be older than the episode
            hits, _ = await self._search(expired, about, fresh=True)
            sources = await self._sources(hits, media)
        if not sources:
            sources = await self._find_by_name(media, trackers, about)
        return Findings(tuple(await self._with_tracks(_steps.merge_duplicates(sources))), problems)

    def _allowed_trackers(self, allowed: frozenset[str] | None) -> list[Tracker]:
        return [t for t in self._trackers.values() if allowed is None or t.id in allowed]

    async def _with_tracks(self, sources: list[Source]) -> list[Source]:
        """The sources with the most seeders first, with the actual languages where the tracker tells them."""
        known = await self._known_tracks(sources)
        ranked = [
            _steps.apply_tracks(source, known.get(_key(source)))
            for source in sorted(sources, key=lambda source: source.seeders, reverse=True)
        ]
        detailed = {tracker.id for tracker in self._trackers.values() if tracker.has_details}
        unknown = [source for source in ranked if _key(source) not in known and source.tracker_id in detailed]
        asked = unknown[:_DESCRIBED_SOURCES]
        if not asked:
            return ranked
        loading = [asyncio.create_task(self._load_tracks(*_key(source))) for source in asked]
        self._background.update(loading)
        for task in loading:
            task.add_done_callback(self._background.discard)
        # Whatever does not arrive in time is stored in the background, for the next time.
        done, _ = await asyncio.wait(loading, timeout=_TRACKS_TIMEOUT_SECONDS)
        found = {
            _key(source): task.result() for source, task in zip(asked, loading, strict=True) if task in done
        }
        return [_steps.apply_tracks(source, found.get(_key(source))) for source in ranked]

    async def _known_tracks(self, sources: list[Source]) -> dict[tuple[str, str], Tracks]:
        keys = {_key(source) for source in sources}

        def work(session: Session) -> dict[tuple[str, str], Tracks]:
            rows = session.query(TracksRow).filter(TracksRow.torrent_id.in_({key[1] for key in keys}))
            found = {
                (row.tracker_id, row.torrent_id): Tracks(
                    tuple(row.audio.split()), tuple(row.subtitles.split())
                )
                for row in rows
            }
            return {key: tracks for key, tracks in found.items() if key in keys}

        return await self._db.run(work)

    async def _load_tracks(self, tracker_id: str, torrent_id: str) -> Tracks | None:
        try:
            tracks = parse_tracks(await self._trackers[tracker_id].details(torrent_id))
        except Exception as error:
            logger.info("Az adatlap nem olvasható: %s/%s %s", tracker_id, torrent_id, describe(error))
            return None
        await self._save(
            TracksRow(
                tracker_id=tracker_id,
                torrent_id=torrent_id,
                audio=" ".join(tracks.audio),
                subtitles=" ".join(tracks.subtitles),
            )
        )
        return tracks

    async def _with_numbers(self, media: Media) -> Media:
        """The other numbers of the episode are useful, but not worth a long wait."""
        try:
            async with asyncio.timeout(_NUMBERS_TIMEOUT_SECONDS):
                return await self._metadata.add_numbers(media)
        except TimeoutError:
            return media

    async def _find_by_name(self, media: Media, trackers: list[Tracker], about: str) -> list[Source]:
        """Many torrents have no IMDb identifier, or the wrong one."""
        try:
            async with asyncio.timeout(_NAME_SEARCH_TIMEOUT_SECONDS):
                media = await self._metadata.add_title(media)
                for text in queries(media):
                    query = Query(text, by_name=True)
                    searches = [(tracker, query) for tracker in trackers]
                    hits, _ = await self._search(searches, f"{about}, név szerint: {text}")
                    hits = [hit for hit in hits if hit.imdb_id is None or hit.imdb_id in media.imdb_ids]
                    if sources := await self._sources(hits, media, check_title=True):
                        return sources
        except TimeoutError:
            logger.info("A név szerinti keresés nem ért véget időben.")
        return []

    async def _search(
        self, searches: list[tuple[Tracker, Query]], about: str, *, fresh: bool = False
    ) -> tuple[list[TrackerHit], tuple[Text, ...]]:
        """Asks every tracker at once; a failing tracker only loses its own results."""
        results = await asyncio.gather(
            *(self._search_on(tracker, query, fresh) for tracker, query in searches)
        )
        hits = {(hit.tracker_id, hit.torrent_id): hit for found, _ in results for hit in found}
        problems = tuple(dict.fromkeys(problem for _, problem in results if problem))
        if searches:
            names = ((tracker.id, tracker.name) for tracker, _ in searches)
            logger.info("Trackerek: %s: %s", about, _journal.answers(names, list(hits.values()), problems))
        return list(hits.values()), problems

    async def _search_on(
        self, tracker: Tracker, query: Query, fresh: bool
    ) -> tuple[list[TrackerHit], Text | None]:
        hits, problem = await self._try_search(tracker, query, fresh)
        if problem:
            self._problems[tracker.id] = problem
        else:
            self._problems.pop(tracker.id, None)
        await self._save_new_cookie(tracker)
        return hits, problem

    async def _save_new_cookie(self, tracker: Tracker) -> None:
        if tracker.has_new_cookie and self._trackers.get(tracker.id) is tracker:
            tracker.has_new_cookie = False
            await self.save_account(tracker.id, tracker.credentials)

    async def _try_search(
        self, tracker: Tracker, query: Query, fresh: bool
    ) -> tuple[list[TrackerHit], Text | None]:
        try:
            async with asyncio.timeout(_SEARCH_TIMEOUT_SECONDS):
                hits = await self._hits.get((tracker.id, query), lambda: tracker.search(query), fresh=fresh)
        except TimeoutError:
            return [], Text("A(z) {tracker} nem válaszolt időben.", tracker=tracker.name)
        except AppError as error:
            return [], error.text
        except Exception as error:
            logger.warning("A keresés sikertelen: %s %s", tracker.id, describe(error))
            return [], Text("A(z) {tracker} most nem érhető el.", tracker=tracker.name)
        return hits, None

    async def _sources(
        self, hits: list[TrackerHit], media: Media, *, check_title: bool = False
    ) -> list[Source]:
        found = await asyncio.gather(*(self._source(hit, media, check_title) for hit in _likely(hits, media)))
        return [source for source in found if source]

    async def _source(self, hit: TrackerHit, media: Media, check_title: bool) -> Source | None:
        """The playable file of a result, if it has one."""
        imdb_id = hit.imdb_id or (media.imdb_ids[0] if media.imdb_ids else None)
        torrent = await self._fetch(hit, imdb_id=None if check_title else imdb_id)
        if torrent is None or (
            check_title and hit.imdb_id not in media.imdb_ids and not is_about(torrent.name, media)
        ):
            return None
        if check_title and imdb_id:
            await self._stored(hit.tracker_id, hit.torrent_id, imdb_id=imdb_id)
        try:
            file = pick_file(torrent, media)
            return self._describe(hit, torrent, file, media) if file else None
        except Exception as error:
            logger.error("Olvashatatlan torrent: %s/%s %s", hit.tracker_id, hit.torrent_id, describe(error))
            return None

    async def _fetch(self, hit: TrackerHit, *, imdb_id: str | None = None) -> Torrent | None:
        """The contents of a result; one broken torrent must not spoil the other results."""
        tracker = self._trackers.get(hit.tracker_id)
        if tracker is None:  # its account has just been removed
            return None
        try:
            async with asyncio.timeout(_FETCH_TIMEOUT_SECONDS):
                return read_torrent(await self._torrent_data(tracker, hit, imdb_id=imdb_id))
        except Exception as error:
            logger.warning("A torrent kimarad: %s/%s %s", hit.tracker_id, hit.torrent_id, describe(error))
            return None

    def _describe(self, hit: TrackerHit, torrent: Torrent, file: TorrentFile, media: Media) -> Source:
        tracker = available_trackers()[hit.tracker_id]
        assume_hungarian = tracker.is_hungarian or hit.hungarian
        subtitles = find_subtitles(torrent, file, media, assume_hungarian=assume_hungarian)
        return _steps.describe(hit, tracker.name, torrent, file, subtitles)

    async def _torrent_data(self, tracker: Tracker, hit: TrackerHit, *, imdb_id: str | None = None) -> bytes:
        known_imdb = imdb_id or hit.imdb_id
        stored = await self._stored(hit.tracker_id, hit.torrent_id, imdb_id=known_imdb)
        if stored is not None:
            return stored
        data = await tracker.download(hit.download_url)
        await self.save_torrent(hit.tracker_id, hit.torrent_id, data, imdb_id=known_imdb)
        return data

    async def save_torrent(
        self, tracker_id: str, torrent_id: str, data: bytes, *, imdb_id: str | None = None
    ) -> None:
        read_torrent(data)  # do not store a broken file
        await self._save(
            TorrentFileRow(
                tracker_id=tracker_id, torrent_id=torrent_id, data=data, used_at=utc_now(), imdb_id=imdb_id
            )
        )

    async def _save(self, row: Table) -> None:
        """Inserts the row, or replaces the one with the same key."""

        def work(session: Session) -> None:
            session.merge(row)

        await self._db.run(work)

    async def _stored(self, tracker_id: str, torrent_id: str, *, imdb_id: str | None = None) -> bytes | None:
        data, _ = await self._stored_entry(tracker_id, torrent_id, imdb_id=imdb_id)
        return data

    async def _stored_entry(
        self, tracker_id: str, torrent_id: str, *, imdb_id: str | None = None
    ) -> tuple[bytes | None, str | None]:
        def work(session: Session) -> tuple[bytes | None, str | None]:
            row = session.get(TorrentFileRow, (tracker_id, torrent_id))
            if row is None:
                return None, None
            if (now := utc_now()) - row.used_at > timedelta(days=1):
                row.used_at = now
            if imdb_id and not row.imdb_id:
                row.imdb_id = imdb_id
            return row.data, row.imdb_id

        return await self._db.run(work)

    async def forget_unused(self, before: datetime, *, keep: Collection[tuple[str, str]]) -> int:
        """Deletes the .torrent files not needed since then, except those of the given torrents.

        Returns how many there were. Playback links to them stop working, but a search finds them again.
        """

        def work(session: Session) -> int:
            keys = session.execute(
                select(TorrentFileRow.tracker_id, TorrentFileRow.torrent_id).where(
                    TorrentFileRow.used_at < before
                )
            )
            unused = [
                (tracker_id, torrent_id)
                for tracker_id, torrent_id in keys
                if (tracker_id, torrent_id) not in keep
            ]
            for table in (TorrentFileRow, TracksRow):
                for key in unused:
                    if row := session.get(table, key):
                        session.delete(row)
            return len(unused)

        return await self._db.run(work)

    def needs_whole_torrent(self, tracker_id: str) -> bool:
        """Whether to download the whole torrent, not just what is watched."""
        chosen = self._whole.get(tracker_id)
        tracker = self._trackers.get(tracker_id)
        return chosen if chosen is not None else tracker is not None and tracker.needs_whole_torrent

    async def use_whole_torrents(self, tracker_id: str, wanted: bool) -> None:
        """Applies to a torrent from the next time it is opened. Nothing is deleted if it is turned off."""

        def change(row: TrackerAccountRow) -> None:
            row.whole_torrents = wanted

        await self._change_account(tracker_id, change)
        self._whole[tracker_id] = wanted

    def heeds_owed(self, tracker_id: str) -> bool:
        """Whether what the tracker wants to have seeded must not be deleted."""
        return tracker_id not in self._heedless

    async def set_heeds_owed(self, tracker_id: str, heeds: bool) -> None:
        def change(row: TrackerAccountRow) -> None:
            row.heeds_owed = heeds

        await self._change_account(tracker_id, change)
        (self._heedless.discard if heeds else self._heedless.add)(tracker_id)

    async def _change_account(self, tracker_id: str, change: Callable[[TrackerAccountRow], None]) -> None:
        def work(session: Session) -> None:
            row = session.get(TrackerAccountRow, tracker_id)
            if row is None:
                raise NotFound("Nincs beállított fiók: {tracker}", tracker=tracker_id)
            change(row)

        await self._db.run(work)

    async def owed_seeds(self, tracker_id: str) -> dict[str, str | None]:
        """What still has to be seeded according to the tracker, and for how long if it tells."""
        async with asyncio.timeout(_OWED_TIMEOUT_SECONDS):
            return await self._tracker(tracker_id).owed_seeds()

    async def settled_seeds(self, tracker_id: str) -> set[str]:
        """What the tracker says does not have to be seeded any more. Empty if it does not tell."""
        async with asyncio.timeout(_OWED_TIMEOUT_SECONDS):
            return await self._tracker(tracker_id).settled_seeds()

    def _tracker(self, tracker_id: str) -> Tracker:
        tracker = self._trackers.get(tracker_id)
        if tracker is None:
            raise NotFound("Nincs beállított fiók: {tracker}", tracker=tracker_id)
        return tracker

    async def torrent_file(self, tracker_id: str, torrent_id: str) -> bytes:
        """The .torrent file needed for playback, already downloaded by an earlier search."""
        data = await self._stored(tracker_id, torrent_id)
        if data is None:
            raise NotFound("Ez a torrent már nem érhető el, keresd meg újra.")
        return data


def _likely(hits: list[TrackerHit], media: Media, *, whole_season: bool = False) -> list[TrackerHit]:
    """The ones worth opening: a long series may have hundreds of torrents, one for each episode.

    What seems to be about another episode comes last, and only the first few of each tracker are kept.
    """
    ranked = sorted(hits, key=lambda hit: not may_contain(hit.name, media, whole_season=whole_season))
    seen: Counter[str] = Counter()
    likely: list[TrackerHit] = []
    for hit in ranked:
        seen[hit.tracker_id] += 1
        if seen[hit.tracker_id] <= _MAX_HITS_PER_TRACKER:
            likely.append(hit)
    return likely


def _key(source: Source) -> tuple[str, str]:
    return source.tracker_id, source.torrent_id
