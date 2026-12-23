import logging
import time
from collections.abc import AsyncGenerator, Awaitable, Callable, Collection
from contextlib import aclosing
from dataclasses import dataclass
from functools import partial

from hunsource.areas.cloud import Cloud, CloudFile
from hunsource.areas.discovery import Discovery, Source
from hunsource.areas.engine import Engine, Torrent, TorrentFile, read_torrent
from hunsource.areas.playback._history import History, Playing, Viewing, Watched
from hunsource.areas.playback._links import LinkSigner, Target
from hunsource.areas.playback._preload import Preloader
from hunsource.areas.playback._ranges import ByteRange, parse_range
from hunsource.areas.retention import Retention
from hunsource.core.db import Database
from hunsource.core.errors import Forbidden, NotFound, TooMany, Unavailable

logger = logging.getLogger(__name__)

_WAIT_FOR_START_SECONDS = 0.4
_WAIT_FOR_SWITCH_SECONDS = 5  # some players ask for the subtitle before the video
_MIN_WATCHED_BYTES = 4 * 1024 * 1024


@dataclass(frozen=True, slots=True)
class Media:
    """A file that can be served, and the range requested from it."""

    name: str
    size: int
    range: ByteRange
    # The requested part of the file. Only this starts the download; opening the link does not.
    read: Callable[[], AsyncGenerator[bytes]]


@dataclass(frozen=True, slots=True)
class Choice:
    """A source as one user sees it."""

    source: Source
    downloaded: bool
    last_used: bool
    downloaded_percent: int = 0  # 0..100; 100 only when the entire file is on the disk
    in_cloud: bool = False  # it would be played from there, so it takes no space


class Playback:
    def __init__(
        self,
        db: Database,
        discovery: Discovery,
        engine: Engine,
        retention: Retention,
        cloud: Cloud,
        signing_key: str,
    ) -> None:
        self._discovery = discovery
        self._engine = engine
        self._retention = retention
        self._cloud = cloud
        self._links = LinkSigner(signing_key)
        self._history = History(db)
        self._preloader = Preloader(engine)

    async def close(self) -> None:
        await self._preloader.close()

    def token(self, source: Source, file: TorrentFile) -> str:
        return self._links.sign(Target(source.tracker_id, source.torrent_id, file.index))

    async def now_playing(self, viewer: str, among: Collection[Source]) -> Source | None:
        """Which of these the user is watching."""
        sources = {source.info_hash: source for source in among}
        played = await self._history.now_playing(viewer, sources, _WAIT_FOR_START_SECONDS)
        return sources[played] if played else None

    async def in_cloud(self, sources: Collection[Source]) -> frozenset[str]:
        """The info hashes of those that would be played from the cloud."""
        return await self._cloud.known(
            {source.info_hash for source in sources if not self._engine.has_torrent(source.info_hash)}
        )

    async def choices(
        self, viewer: str, sources: Collection[Source], in_cloud: Collection[str] = ()
    ) -> list[Choice]:
        """What is on the disk comes first, then what this user watched last, e.g. the same season pack."""
        last_used = await self._history.last_used(viewer, {source.info_hash for source in sources})
        choices: list[Choice] = []
        for source in sources:
            done = self._engine.file_done(source.info_hash, source.file.index)
            percent = _downloaded_percent(done, source.file.size)
            choices.append(
                Choice(
                    source,
                    downloaded=percent == 100,
                    last_used=source.info_hash == last_used,
                    downloaded_percent=percent,
                    in_cloud=source.info_hash in in_cloud,
                )
            )
        return sorted(
            choices,
            key=lambda choice: (not choice.downloaded, not choice.last_used, -choice.downloaded_percent),
        )

    def playing(self) -> list[Playing]:
        """What is being watched now, by anybody."""
        return self._history.active()

    async def watched(self, limit: int = 100) -> list[Watched]:
        return await self._history.recent(limit)

    async def check_subtitle(self, token: str, viewer: str, *, may_borrow: bool) -> None:
        """Refuses a subtitle that would start a torrent which is not the one being watched.

        If the played video has no subtitles, Nuvio on TVs takes those of every other source in the
        list, and downloads them one after the other to compare them.
        """
        target = self._links.read(token)
        if may_borrow and not self._discovery.needs_whole_torrent(target.tracker_id):
            return
        torrent = read_torrent(await self._discovery.torrent_file(target.tracker_id, target.torrent_id))
        info_hash = torrent.info_hash
        if self._engine.has_torrent(info_hash) or not self._history.plays_another(viewer, info_hash):
            return
        if await self._history.now_playing(viewer, {info_hash}, _WAIT_FOR_SWITCH_SECONDS) is None:
            raise Forbidden("Ez a felirat egy másik torrentben van, nem abban, amit nézel.")

    async def open(
        self,
        token: str,
        range_header: str | None,
        *,
        viewer: str | None = None,
        started_by: str | None = None,
        max_streams: int | None = None,
        max_storage_gb: int | None = None,
        allowed_trackers: Collection[str] | None = None,
        preload_next: bool = True,
    ) -> Media:
        """The file behind the link. `viewer` is the user if this is the video they are watching.

        For anything else, `started_by` tells whose torrent it is going to be if it is a new one. Its size
        is only checked if the whole torrent has to be downloaded for it: a subtitle alone is tiny.
        """
        target = self._links.read(token)
        if allowed_trackers is not None and target.tracker_id not in allowed_trackers:
            raise Forbidden("Ez a tracker nálad nem érhető el.")
        torrent = read_torrent(await self._discovery.torrent_file(target.tracker_id, target.torrent_id))
        if not 0 <= target.file_index < len(torrent.files):
            raise NotFound("A torrentben nincs ilyen fájl.")
        file = torrent.files[target.file_index]
        requested = parse_range(range_header, file.size)
        viewing = Viewing(viewer, torrent.info_hash, file.index) if viewer else None
        if viewing and max_streams is not None and self._history.others_open(viewing) >= max_streams:
            raise TooMany("Egyszerre legfeljebb {count} lejátszás mehet.", count=max_streams)
        owner = viewer or started_by
        check_space = partial(
            self._check_space, target, torrent, file, owner, max_storage_gb, is_watched=viewing is not None
        )
        # What is on the server stays there: its tracker counts it as ours.
        in_cloud = (
            None if self._engine.has_torrent(torrent.info_hash) else await self._cloud.find(torrent, file)
        )
        if in_cloud is None:
            await check_space()
        if viewing:
            await self._history.started(viewing, torrent, file)
        read = partial(
            self._read,
            target,
            torrent,
            file,
            requested,
            viewing,
            started_by=owner,
            preload_next=preload_next,
        )
        if in_cloud:
            read = partial(self._read_cloud, in_cloud, file, requested, viewing, check_space, read)
        return Media(file.name, file.size, requested, read)

    async def _check_space(
        self,
        target: Target,
        torrent: Torrent,
        file: TorrentFile,
        owner: str | None,
        max_storage_gb: int | None,
        *,
        is_watched: bool,
    ) -> None:
        """Raises an error if this file may not be downloaded to the server."""
        if not self._engine.has_file(torrent.info_hash, file.index, file.size) and (
            problem := await self._engine.storage_problem()
        ):
            raise Unavailable(problem)  # the player would wait for minutes, and not know why
        if owner is None or max_storage_gb is None:
            return
        torrent_size = sum(item.size for item in torrent.files)
        is_large = is_watched or self._retention.needs_whole(torrent.info_hash, target.tracker_id)
        if is_large and not self._retention.quota(owner, max_storage_gb).fits(
            torrent.info_hash, target.tracker_id, file.index, file.size, torrent_size
        ):
            raise Forbidden("Elérted a tárhelykeretedet ({limit} GiB).", limit=max_storage_gb)

    async def _read_cloud(
        self,
        in_cloud: CloudFile,
        file: TorrentFile,
        requested: ByteRange,
        viewing: Viewing | None,
        check_space: Callable[[], Awaitable[None]],
        read_torrent_from: Callable[..., AsyncGenerator[bytes]],
    ) -> AsyncGenerator[bytes]:
        """From the cloud; if that breaks off, the rest comes from the torrent."""
        position = requested.start
        started = time.monotonic()
        if viewing:
            self._history.connected(viewing, 1)
        try:
            async with aclosing(self._cloud.read(in_cloud, requested.start, requested.end)) as chunks:
                async for chunk in chunks:
                    if viewing and position == 0:
                        seconds = time.monotonic() - started
                        logger.info("Lejátszás a TorBoxról: %s, első adat %.1f s", file.name, seconds)
                    position += len(chunk)
                    if viewing:
                        self._history.read(viewing, position, len(chunk))
                    yield chunk
            return
        except Unavailable:
            await check_space()
        finally:
            if viewing:
                self._history.connected(viewing, -1)
        async with aclosing(read_torrent_from(start=position)) as chunks:
            async for chunk in chunks:
                yield chunk

    async def _read(
        self,
        target: Target,
        torrent: Torrent,
        file: TorrentFile,
        requested: ByteRange,
        viewing: Viewing | None,
        *,
        started_by: str | None,
        preload_next: bool,
        start: int | None = None,
    ) -> AsyncGenerator[bytes]:
        """`start` is given if the beginning of the range has already been read from elsewhere."""
        first = requested.start if start is None else start
        await self._retention.watched(
            torrent.info_hash,
            target.tracker_id,
            target.torrent_id,
            user_id=started_by,
        )
        whole = self._retention.needs_whole(torrent.info_hash, target.tracker_id)
        chunks = self._engine.read(torrent, file.index, first, requested.end, whole=whole)
        position, total = first, 0
        started = time.monotonic()
        if viewing:
            self._history.connected(viewing, 1)
        try:
            async with aclosing(chunks):
                async for chunk in chunks:
                    if viewing and position == 0:
                        logger.info("Lejátszás: %s, első adat %.1f s", file.name, time.monotonic() - started)
                        self._preloader.load_end(torrent, file)
                    if viewing and position == first:
                        self._cloud.offer(target.tracker_id, torrent)
                    position += len(chunk)
                    if viewing:
                        total = self._history.read(viewing, position, len(chunk))
                    yield chunk
        finally:
            if viewing:
                self._history.connected(viewing, -1)
            # Players often ask for a few megabytes at a time, or leave when their buffer is full.
            if total and preload_next:
                self._prepare_following(torrent, file, position, total)

    def _prepare_following(self, torrent: Torrent, file: TorrentFile, position: int, total: int) -> None:
        """Prepares the next episode when nothing more has to be downloaded for this one."""
        # Looking into a video, or reading the index at its end, is not watching.
        is_watched = total >= max(_MIN_WATCHED_BYTES, file.size // 20)
        if is_watched and self._engine.has_rest(torrent, file.index, position):
            self._preloader.load_following(torrent, file)


def _downloaded_percent(done: int, size: int) -> int:
    if size <= 0 or done <= 0:
        return 0
    if done >= size:
        return 100
    return min(99, max(1, (done * 100) // size))
