import asyncio
import logging
import time
from collections import Counter
from collections.abc import Callable, Collection, Coroutine
from dataclasses import replace
from datetime import datetime
from functools import partial
from typing import Any

import httpx2 as httpx

from hunsource.areas.discovery import _journal, _steps
from hunsource.areas.discovery._accounts import TrackerAccounts
from hunsource.areas.discovery._library import Library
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
from hunsource.areas.discovery._subtitles import find_subtitles
from hunsource.areas.discovery._titles import is_about, plain, queries
from hunsource.areas.discovery._tracks import Tracks, parse_tracks
from hunsource.areas.discovery.trackers import available_trackers
from hunsource.areas.discovery.trackers.base import Tracker
from hunsource.areas.engine import Torrent, TorrentFile, read_torrent
from hunsource.areas.metadata import Episode, Media, MediaId, Metadata
from hunsource.core.cache import Cache, Latest
from hunsource.core.db import Database
from hunsource.core.errors import AppError, NotFound
from hunsource.core.log import describe
from hunsource.core.tasks import Background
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

# Opens the torrent of a result, and tells what is wanted from it, if anything.
type _Read[T] = Callable[[TrackerHit, Media], Coroutine[Any, Any, T | None]]


class Discovery:
    def __init__(
        self, db: Database, metadata: Metadata, transport: httpx.AsyncBaseTransport | None = None
    ) -> None:
        self._accounts = TrackerAccounts(db, transport)
        self._library = Library(db)
        self._metadata = metadata
        self._findings: Cache[tuple[MediaId, frozenset[str] | None], Findings] = Cache(
            max_entries=100, ttl_seconds=60
        )
        self._hits: Cache[tuple[str, Query], list[TrackerHit]] = Cache(
            max_entries=1000, ttl_seconds=1800, stale_seconds=24 * 3600
        )
        self._listings: Cache[tuple[str, frozenset[str] | None], list[Listing]] = Cache(
            max_entries=50, ttl_seconds=300
        )
        self._listed: Latest[tuple[str, str], TrackerHit] = Latest(_MAX_REMEMBERED_HITS)
        self._background = Background()

    async def start(self) -> None:
        await self._accounts.start()

    async def close(self) -> None:
        await self._background.close()
        await self._accounts.close()

    # --- the accounts and what is stored, see `_accounts.py` and `_library.py` ---

    def trackers(self) -> list[TrackerState]:
        """Every tracker the program knows, with or without an account."""
        return self._accounts.states()

    async def add_tracker(self, tracker_id: str, credentials: Credentials) -> None:
        """Logs in to the tracker and, on success, saves the account. Replaces any previous account."""
        await self._accounts.add(tracker_id, credentials)

    async def save_account(
        self, tracker_id: str, credentials: Credentials, *, whole_torrents: bool | None = None
    ) -> None:
        """Stores the account without trying it; it is used from the next start."""
        await self._accounts.save(tracker_id, credentials, whole_torrents=whole_torrents)

    async def remove_tracker(self, tracker_id: str) -> None:
        """Forgets the account. What was downloaded from there stays, because it has to be seeded."""
        await self._accounts.remove(tracker_id)

    def needs_whole_torrent(self, tracker_id: str) -> bool:
        """Whether to download the whole torrent, not just what is watched."""
        return self._accounts.needs_whole(tracker_id)

    async def use_whole_torrents(self, tracker_id: str, wanted: bool) -> None:
        """Applies to a torrent from the next time it is opened. Nothing is deleted if it is turned off."""
        await self._accounts.use_whole(tracker_id, wanted)

    def heeds_owed(self, tracker_id: str) -> bool:
        """Whether what the tracker wants to have seeded must not be deleted."""
        return self._accounts.heeds_owed(tracker_id)

    async def set_heeds_owed(self, tracker_id: str, heeds: bool) -> None:
        await self._accounts.set_heeds_owed(tracker_id, heeds)

    async def owed_seeds(self, tracker_id: str) -> dict[str, str | None]:
        """What still has to be seeded according to the tracker, and for how long if it tells."""
        async with asyncio.timeout(_OWED_TIMEOUT_SECONDS):
            return await self._accounts.get(tracker_id).owed_seeds()

    async def settled_seeds(self, tracker_id: str) -> set[str]:
        """What the tracker says does not have to be seeded any more. Empty if it does not tell."""
        async with asyncio.timeout(_OWED_TIMEOUT_SECONDS):
            return await self._accounts.get(tracker_id).settled_seeds()

    async def torrent_file(self, tracker_id: str, torrent_id: str) -> bytes:
        """The .torrent file needed for playback, already downloaded by an earlier search."""
        return (await self._library.get((tracker_id, torrent_id))).data

    async def save_torrent(self, tracker_id: str, torrent_id: str, data: bytes) -> None:
        await self._library.save((tracker_id, torrent_id), data)

    async def forget_unused(self, before: datetime, *, keep: Collection[tuple[str, str]]) -> int:
        """Deletes the .torrent files not needed since then, except those of the given torrents.

        Returns how many there were. Playback links to them stop working, but a search finds them again.
        """
        return await self._library.forget_unused(before, keep=keep)

    # --- searching ---

    async def search(
        self, text: str, *, series: bool, allowed_trackers: Collection[str] | None = None
    ) -> list[Listing]:
        """The torrents with this name, the ones with the most seeders first."""
        # Players ask for the movies and the series separately, at the same time.
        words = plain(text)
        allowed = _frozen(allowed_trackers)
        found = await self._listings.get(
            (words, allowed), lambda: self._list(Query(words, by_name=True), allowed)
        )
        return [listing for listing in found if bool(listing.episodes) == series]

    async def _list(self, query: Query, allowed: frozenset[str] | None) -> list[Listing]:
        searches = [(tracker, query) for tracker in self._accounts.among(allowed)]
        hits, _ = await self._search(searches, f"név szerint: {query.text}")
        hits.sort(key=lambda hit: hit.seeders, reverse=True)
        found = await asyncio.gather(*(self._listing(hit) for hit in hits[:_MAX_LISTED]))
        return [listing for listing in found if listing]

    async def _listing(self, hit: TrackerHit) -> Listing | None:
        torrent = await self._fetch(hit)
        if torrent is None or largest_video(torrent) is None:
            return None
        self._listed[_key(hit)] = hit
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
        trackers = self._accounts.among(allowed_trackers)
        if not trackers:
            return []
        if season is not None:
            media_id = replace(media_id, season=season, episode=episode or 1)
        media = await self._with_numbers(await self._metadata.identify(media_id))
        about = _journal.asked(media_id)
        read, whole_season = partial(self._release, season=season, episode=episode), episode is None
        hits, _ = await self._search(_by_identifier(media, trackers), about, fresh=True)
        if hits:
            return await _read_likely(hits, media, read, whole_season=whole_season)
        # If no catalogue knows the identifier, the title has to be enough.
        any_identifier = not media.imdb_ids
        return await self._by_name(
            media, trackers, about, read, whole_season=whole_season, any_identifier=any_identifier
        )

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
        key = (tracker_id, torrent_id)
        stored = await self._library.get(key)
        torrent = read_torrent(stored.data)
        if tracker_id not in available_trackers():
            raise NotFound("Ismeretlen tracker: {tracker}", tracker=tracker_id)
        if hit := self._listed.get(key):
            return replace(hit, imdb_id=hit.imdb_id or stored.imdb_id), torrent
        unknown = TrackerHit(tracker_id, torrent_id, "", stored.imdb_id, 0, hungarian=False, resolution=None)
        return unknown, torrent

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
        allowed = _frozen(allowed_trackers)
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
        if not self._accounts.among():
            return Findings((), (Text("Nincs beállított tracker."),))
        trackers = self._accounts.among(allowed)
        if not trackers:
            return Findings((), (Text("Nincs engedélyezett tracker a fiókodhoz."),))
        try:
            async with asyncio.timeout(_IDENTIFY_TIMEOUT_SECONDS):
                media = await self._metadata.identify(media_id)
        except NotFound as error:
            return Findings((), (error.text,))
        except TimeoutError:
            return Findings((), (_NO_ANSWER,))
        searches = _by_identifier(media, trackers)
        expired = [(t, query) for t, query in searches if self._hits.is_expired((t.id, query))]
        about = _journal.asked(media_id)
        (hits, problems), media = await asyncio.gather(
            self._search(searches, about), self._with_numbers(media)
        )
        logger.info(
            "Értelmezés: %s → %s", about, _journal.understood(media, self._metadata.known_title(media))
        )
        sources = await _read_likely(hits, media, self._source)
        if not sources and expired:  # the stored results may be older than the episode
            hits, _ = await self._search(expired, about, fresh=True)
            sources = await _read_likely(hits, media, self._source)
        if not sources:
            sources = await self._by_name(media, trackers, about, partial(self._source, check_title=True))
        return Findings(tuple(await self._with_tracks(_steps.merge_duplicates(sources))), problems)

    async def _with_tracks(self, sources: list[Source]) -> list[Source]:
        """The sources with the most seeders first, with the actual languages where the tracker tells them."""
        known = await self._library.tracks({_key(source) for source in sources})
        ranked = [
            _steps.apply_tracks(source, known.get(_key(source)))
            for source in sorted(sources, key=lambda source: source.seeders, reverse=True)
        ]
        detailed = {tracker.id for tracker in self._accounts.among() if tracker.has_details}
        unknown = [source for source in ranked if _key(source) not in known and source.tracker_id in detailed]
        asked = unknown[:_DESCRIBED_SOURCES]
        if not asked:
            return ranked
        loading = [self._background.start(self._load_tracks(_key(source))) for source in asked]
        # Whatever does not arrive in time is stored in the background, for the next time.
        done, _ = await asyncio.wait(loading, timeout=_TRACKS_TIMEOUT_SECONDS)
        found = {
            _key(source): task.result() for source, task in zip(asked, loading, strict=True) if task in done
        }
        return [_steps.apply_tracks(source, found.get(_key(source))) for source in ranked]

    async def _load_tracks(self, key: tuple[str, str]) -> Tracks | None:
        tracker_id, torrent_id = key
        try:
            tracks = parse_tracks(await self._accounts.get(tracker_id).details(torrent_id))
        except Exception as error:
            logger.info("Az adatlap nem olvasható: %s/%s %s", tracker_id, torrent_id, describe(error))
            return None
        await self._library.save_tracks(key, tracks)
        return tracks

    async def _with_numbers(self, media: Media) -> Media:
        """The other numbers of the episode are useful, but not worth a long wait."""
        try:
            async with asyncio.timeout(_NUMBERS_TIMEOUT_SECONDS):
                return await self._metadata.add_numbers(media)
        except TimeoutError:
            return media

    async def _by_name[T](
        self,
        media: Media,
        trackers: list[Tracker],
        about: str,
        read: _Read[T],
        *,
        whole_season: bool = False,
        any_identifier: bool = False,
    ) -> list[T]:
        """Many torrents have no IMDb identifier.

        Searches for one title after the other, until `read` finds something in the results. It gets the
        titles too, because without them no name would fit. A remake may have the same title, so what the
        tracker lists under another identifier is left out, unless `any_identifier` will do.

        When the time is up, what was found until then is returned.
        """
        found: list[T] = []
        try:
            async with asyncio.timeout(_NAME_SEARCH_TIMEOUT_SECONDS):
                media = await self._metadata.add_title(media)
                for text in queries(media):
                    searches = [(tracker, Query(text, by_name=True)) for tracker in trackers]
                    hits, _ = await self._search(searches, f"{about}, név szerint: {text}")
                    fitting = [
                        hit for hit in hits if any_identifier or hit.imdb_id in (None, *media.imdb_ids)
                    ]
                    await _read_likely(fitting, media, read, whole_season=whole_season, found=found)
                    if found:
                        break
        except TimeoutError:
            logger.info("A név szerinti keresés nem ért véget időben.")
        return found

    async def _search(
        self, searches: list[tuple[Tracker, Query]], about: str, *, fresh: bool = False
    ) -> tuple[list[TrackerHit], tuple[Text, ...]]:
        """Asks every tracker at once; a failing tracker only loses its own results."""
        results = await asyncio.gather(
            *(self._search_on(tracker, query, fresh) for tracker, query in searches)
        )
        hits = {_key(hit): hit for found, _ in results for hit in found}
        problems = tuple(dict.fromkeys(problem for _, problem in results if problem))
        if searches:
            names = ((tracker.id, tracker.name) for tracker, _ in searches)
            logger.info("Trackerek: %s: %s", about, _journal.answers(names, list(hits.values()), problems))
        return list(hits.values()), problems

    async def _search_on(
        self, tracker: Tracker, query: Query, fresh: bool
    ) -> tuple[list[TrackerHit], Text | None]:
        hits, problem = await self._try_search(tracker, query, fresh)
        await self._accounts.searched(tracker, problem)
        return hits, problem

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

    async def _source(self, hit: TrackerHit, media: Media, check_title: bool = False) -> Source | None:
        """The playable file of a result, if it has one."""
        imdb_id = hit.imdb_id or (media.imdb_ids[0] if media.imdb_ids else None)
        torrent = await self._fetch(hit, imdb_id=None if check_title else imdb_id)
        if torrent is None or (
            check_title and hit.imdb_id not in media.imdb_ids and not is_about(torrent.name, media)
        ):
            return None
        if check_title and imdb_id:
            await self._library.find(_key(hit), imdb_id=imdb_id)
        try:
            file = pick_file(torrent, media)
            return self._describe(hit, torrent, file, media) if file else None
        except Exception as error:
            logger.error("Olvashatatlan torrent: %s/%s %s", hit.tracker_id, hit.torrent_id, describe(error))
            return None

    async def _fetch(self, hit: TrackerHit, *, imdb_id: str | None = None) -> Torrent | None:
        """The contents of a result; one broken torrent must not spoil the other results."""
        tracker = self._accounts.find(hit.tracker_id)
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
        key, known_imdb = _key(hit), imdb_id or hit.imdb_id
        if stored := await self._library.find(key, imdb_id=known_imdb):
            return stored.data
        data = await tracker.download(hit.download_url)
        await self._library.save(key, data, imdb_id=known_imdb)
        return data


def _frozen(allowed: Collection[str] | None) -> frozenset[str] | None:
    """As a part of the key of what is stored: users who may use the same trackers get the same results."""
    return None if allowed is None else frozenset(allowed)


def _by_identifier(media: Media, trackers: list[Tracker]) -> list[tuple[Tracker, Query]]:
    return [(tracker, Query(id)) for id in media.imdb_ids for tracker in trackers]


async def _read_likely[T](
    hits: list[TrackerHit],
    media: Media,
    read: _Read[T],
    *,
    whole_season: bool = False,
    found: list[T] | None = None,
) -> list[T]:
    """Reads the likely ones at once, and returns what they had, in the order of the results.

    Whoever may run out of time gives a list for it: what is ready gets there even if the rest does not.
    """
    found = [] if found is None else found
    tasks = [asyncio.create_task(read(hit, media)) for hit in _likely(hits, media, whole_season=whole_season)]
    try:
        await asyncio.gather(*tasks)
    finally:
        ready = [task for task in tasks if task.done() and not task.cancelled() and not task.exception()]
        found.extend(result for task in ready if (result := task.result()) is not None)
    return found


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


def _key(found: Source | TrackerHit) -> tuple[str, str]:
    return found.tracker_id, found.torrent_id
