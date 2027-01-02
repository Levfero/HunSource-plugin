import logging
import time
from collections.abc import AsyncGenerator, Callable, Collection
from contextlib import aclosing
from dataclasses import dataclass
from datetime import datetime
from functools import partial

from hunsource.areas.accounts import User
from hunsource.areas.cloud import Cloud, CloudFile
from hunsource.areas.discovery import Discovery, Listing, Source
from hunsource.areas.engine import Engine, Torrent, TorrentFile, read_torrent
from hunsource.areas.playback._history import History, Playing, Viewing, Watched
from hunsource.areas.playback._links import LinkSigner, Target
from hunsource.areas.playback._preload import Preloader
from hunsource.areas.playback._ranges import ByteRange, parse_range
from hunsource.areas.retention import Retention
from hunsource.core.cache import Latest
from hunsource.core.db import Database
from hunsource.core.errors import Forbidden, NotFound, TooMany, Unavailable

logger = logging.getLogger(__name__)

_WAIT_FOR_START_SECONDS = 0.4
_WAIT_FOR_SWITCH_SECONDS = 5  # some players ask for the subtitle before the video
_MIN_WATCHED_BYTES = 4 * 1024 * 1024
_MAX_REMEMBERED = 1000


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


@dataclass(frozen=True, slots=True)
class _Opened:
    """The file behind a link, and who is going to read it."""

    target: Target
    torrent: Torrent
    file: TorrentFile
    requested: ByteRange
    viewing: Viewing | None  # if this is the video that the user is watching
    may_download: bool  # if not, it can only come from the cloud
    uses_cloud: bool
    owner: str | None  # whose torrent it is going to be if it is a new one
    max_storage_gb: int | None
    preload_next: bool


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
        # The info hash and the index of the files that were read from the torrent.
        self._begun: Latest[tuple[str, int], None] = Latest(_MAX_REMEMBERED)

    async def close(self) -> None:
        await self._preloader.close()

    def token(self, source: Source, file: TorrentFile) -> str:
        return self._links.sign(Target(source.tracker_id, source.torrent_id, file.index))

    async def now_playing(self, viewer: str, among: Collection[Source]) -> Source | None:
        """Which of these the user is watching."""
        sources = {source.info_hash: source for source in among}
        played = await self._history.now_playing(viewer, sources, _WAIT_FOR_START_SECONDS)
        return sources[played] if played else None

    def may_use_cloud(self, user: User) -> bool:
        return user.uses_cloud and self._cloud.is_on

    async def in_cloud(self, user: User, found: Collection[Source | Listing]) -> frozenset[str]:
        """The info hashes of those that this user would play from the cloud."""
        if not self.may_use_cloud(user):
            return frozenset()
        return await self._cloud.known(
            {
                item.info_hash
                for item in found
                if not (
                    isinstance(item, Source)
                    and user.allows_tracker(item.tracker_id)
                    and self._is_here(item.info_hash, item.file)
                )
            }
        )

    def _is_here(self, info_hash: str, file: TorrentFile) -> bool:
        """Whether this video comes from the torrent. The rest of a season pack may come from the cloud.

        What was begun from the torrent is finished from there, even if the cloud has failed meanwhile.
        """
        if (info_hash, file.index) in self._begun:
            return self._engine.has_torrent(info_hash)  # it may have been deleted since
        return self._engine.has_file(info_hash, file.index, file.size)

    async def choices(
        self, viewer: str, sources: Collection[Source], in_cloud: Collection[str] = ()
    ) -> list[Choice]:
        """What is on the disk comes first, then what this user watched last, e.g. the same season pack."""
        last_used = await self._history.last_used(viewer, {source.info_hash for source in sources})
        choices: list[Choice] = []
        for source in sources:
            is_in_cloud = source.info_hash in in_cloud
            # It may be on the disk too: loaded ahead, or for a user who may not use its tracker.
            done = 0 if is_in_cloud else self._engine.file_done(source.info_hash, source.file.index)
            percent = _downloaded_percent(done, source.file.size)
            choices.append(
                Choice(
                    source,
                    downloaded=percent == 100,
                    last_used=source.info_hash == last_used,
                    downloaded_percent=percent,
                    in_cloud=is_in_cloud,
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

    async def last_active(self) -> dict[str, datetime]:
        """When each user watched anything last."""
        return await self._history.last_active()

    async def check_subtitle(self, token: str, viewer: str, *, may_borrow: bool) -> None:
        """Refuses a subtitle that would start a torrent which is not the one being watched.

        If the played video has no subtitles, Nuvio on TVs takes those of every other source in the
        list, and downloads them one after the other to compare them.
        """
        target = self._links.read(token)
        if may_borrow and not self._discovery.needs_whole_torrent(target.tracker_id):
            return
        info_hash = (await self._torrent(target)).info_hash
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
        uses_cloud: bool = True,
        preload_next: bool = True,
    ) -> Media:
        """The file behind the link. `viewer` is the user if this is the video they are watching.

        For anything else, `started_by` tells whose torrent it is going to be if it is a new one. Its size
        is only checked if the whole torrent has to be downloaded for it: a subtitle alone is tiny.

        What is on a tracker that is not allowed can only come from the cloud, even if it is on the disk.
        """
        target = self._links.read(token)
        may_download = allowed_trackers is None or target.tracker_id in allowed_trackers
        uses_cloud = uses_cloud and self._cloud.is_on
        if not may_download and not uses_cloud:
            raise Forbidden("Ez a tracker nálad nem érhető el.")
        torrent = await self._torrent(target)
        if not 0 <= target.file_index < len(torrent.files):
            raise NotFound("A torrentben nincs ilyen fájl.")
        file = torrent.files[target.file_index]
        requested = parse_range(range_header, file.size)
        viewing = Viewing(viewer, torrent.info_hash, file.index) if viewer else None
        if viewing and max_streams is not None and self._history.others_open(viewing) >= max_streams:
            raise TooMany("Egyszerre legfeljebb {count} lejátszás mehet.", count=max_streams)
        opened = _Opened(
            target,
            torrent,
            file,
            requested,
            viewing,
            may_download=may_download,
            uses_cloud=uses_cloud,
            owner=viewer or started_by,
            max_storage_gb=max_storage_gb,
            preload_next=preload_next,
        )
        is_here = may_download and self._is_here(torrent.info_hash, file)
        in_cloud = await self._cloud.find(torrent, file) if uses_cloud and not is_here else None
        if in_cloud is None:
            await self._check_download(opened)
        if viewing:
            await self._history.started(viewing, torrent, file)
        read = (
            partial(self._read_cloud, opened, in_cloud)
            if in_cloud
            else partial(self._read, opened, requested.start)
        )
        return Media(file.name, file.size, requested, read)

    async def _torrent(self, target: Target) -> Torrent:
        return read_torrent(await self._discovery.torrent_file(target.tracker_id, target.torrent_id))

    async def _check_download(self, opened: _Opened) -> None:
        """Raises an error if this file may not come from the torrent."""
        if not opened.may_download:
            raise Forbidden("Ez most nem játszható le a TorBoxról, a trackere pedig nálad nem érhető el.")
        info_hash, tracker_id, file = opened.torrent.info_hash, opened.target.tracker_id, opened.file
        if not self._engine.has_file(info_hash, file.index, file.size) and (
            problem := await self._engine.storage_problem()
        ):
            raise Unavailable(problem)  # the player would wait for minutes, and not know why
        if opened.owner is None or opened.max_storage_gb is None:
            return
        torrent_size = sum(item.size for item in opened.torrent.files)
        is_large = opened.viewing or self._retention.needs_whole(info_hash, tracker_id)
        if is_large and not self._retention.quota(opened.owner, opened.max_storage_gb).fits(
            info_hash, tracker_id, file.index, file.size, torrent_size
        ):
            raise Forbidden("Elérted a tárhelykeretedet ({limit} GiB).", limit=opened.max_storage_gb)

    async def _read_cloud(self, opened: _Opened, in_cloud: CloudFile) -> AsyncGenerator[bytes]:
        """From the cloud; if that breaks off, the rest comes from the torrent."""
        position, end = opened.requested.start, opened.requested.end
        data = self._cloud.read(in_cloud, position, end)
        # Also while the torrent takes over, or another video could start meanwhile, over the user's limit.
        with self._history.connection(opened.viewing):
            try:
                async with aclosing(
                    self._followed(data, opened, position, "Lejátszás a TorBoxról")
                ) as chunks:
                    async for chunk in chunks:
                        position += len(chunk)
                        yield chunk
                return
            except Unavailable:
                await self._check_download(opened)
            async with aclosing(self._read(opened, position)) as chunks:
                async for chunk in chunks:
                    yield chunk

    async def _read(self, opened: _Opened, start: int) -> AsyncGenerator[bytes]:
        """From the torrent, from `start` to the end of what was requested."""
        target, torrent, file, viewing = opened.target, opened.torrent, opened.file, opened.viewing
        self._begun[torrent.info_hash, file.index] = None
        await self._retention.watched(
            torrent.info_hash, target.tracker_id, target.torrent_id, user_id=opened.owner
        )
        whole = self._retention.needs_whole(torrent.info_hash, target.tracker_id)
        data = self._engine.read(torrent, file.index, start, opened.requested.end, whole=whole)
        position = start
        try:
            async with aclosing(self._followed(data, opened, start, "Lejátszás")) as chunks:
                async for chunk in chunks:
                    if viewing and position == 0:
                        self._preloader.load_end(torrent, file)
                    position += len(chunk)
                    yield chunk
        finally:
            # Players often ask for a few megabytes at a time, or leave when their buffer is full.
            if viewing and position > start:
                self._prepare_next(opened, position, self._history.read_bytes(viewing))

    async def _followed(
        self, data: AsyncGenerator[bytes], opened: _Opened, start: int, what: str
    ) -> AsyncGenerator[bytes]:
        """Passes on the data, and notes how far the viewer has got. `what` is for the log."""
        viewing, position, started = opened.viewing, start, time.monotonic()
        with self._history.connection(viewing):
            async with aclosing(data) as chunks:
                async for chunk in chunks:
                    if viewing and position == 0:
                        seconds = time.monotonic() - started
                        logger.info("%s: %s, első adat %.1f s", what, opened.file.name, seconds)
                    position += len(chunk)
                    if viewing:
                        self._history.read(viewing, position, len(chunk))
                    yield chunk

    def _prepare_next(self, opened: _Opened, position: int, total: int) -> None:
        """Gives the torrent to the cloud, and prepares the next episode."""
        torrent, file = opened.torrent, opened.file
        if total < max(_MIN_WATCHED_BYTES, file.size // 20):
            return  # looking into a video, or reading the index at its end, is not watching
        if opened.uses_cloud:
            self._cloud.offer(opened.target.tracker_id, torrent)
        # Not while there is anything left to download for this one.
        if opened.preload_next and self._engine.has_rest(torrent, file.index, position):
            self._preloader.load_following(torrent, file)


def _downloaded_percent(done: int, size: int) -> int:
    if size <= 0 or done <= 0:
        return 0
    if done >= size:
        return 100
    return min(99, max(1, (done * 100) // size))
