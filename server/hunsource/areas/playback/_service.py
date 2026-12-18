from collections.abc import AsyncGenerator, Callable, Collection
from contextlib import aclosing
from dataclasses import dataclass
from functools import partial

from hunsource.areas.discovery import Discovery, Source
from hunsource.areas.engine import Engine, Torrent, TorrentFile, read_torrent
from hunsource.areas.playback._history import History
from hunsource.areas.playback._links import LinkSigner, Target
from hunsource.areas.playback._preload import Preloader
from hunsource.areas.playback._ranges import ByteRange, parse_range
from hunsource.areas.retention import Retention
from hunsource.core.db import Database
from hunsource.core.errors import NotFound

_WAIT_FOR_START_SECONDS = 0.4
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


class Playback:
    def __init__(
        self,
        db: Database,
        discovery: Discovery,
        engine: Engine,
        retention: Retention,
        signing_key: str,
    ) -> None:
        self._discovery = discovery
        self._engine = engine
        self._retention = retention
        self._links = LinkSigner(signing_key)
        self._history = History(db)
        self._preloader = Preloader(engine)
        self._read_bytes: dict[tuple[str, str, int], int] = {}  # by user and file

    async def close(self) -> None:
        await self._preloader.close()

    def token(self, source: Source, file: TorrentFile) -> str:
        return self._links.sign(Target(source.tracker_id, source.torrent_id, file.index))

    async def now_playing(self, viewer: str, among: Collection[Source]) -> Source | None:
        """Which of these the user is watching."""
        sources = {source.info_hash: source for source in among}
        played = await self._history.now_playing(viewer, sources, _WAIT_FOR_START_SECONDS)
        return sources[played] if played else None

    async def choices(self, viewer: str, sources: Collection[Source]) -> list[Choice]:
        """What is on the disk comes first, then what this user watched last, e.g. the same season pack."""
        last_used = await self._history.last_used(viewer, {source.info_hash for source in sources})
        choices = [
            Choice(
                source,
                downloaded=self._engine.has_file(source.info_hash, source.file.index, source.file.size),
                last_used=source.info_hash == last_used,
            )
            for source in sources
        ]
        return sorted(choices, key=lambda choice: (not choice.downloaded, not choice.last_used))

    async def open(self, token: str, range_header: str | None, *, viewer: str | None = None) -> Media:
        """The file behind the link. `viewer` is the user if this is the video they are watching."""
        target = self._links.read(token)
        torrent = read_torrent(await self._discovery.torrent_file(target.tracker_id, target.torrent_id))
        if not 0 <= target.file_index < len(torrent.files):
            raise NotFound("A torrentben nincs ilyen fájl.")
        file = torrent.files[target.file_index]
        requested = parse_range(range_header, file.size)
        if viewer is not None:
            await self._history.started(viewer, torrent.info_hash)
        read = partial(self._read, target, torrent, file, requested, viewer)
        return Media(file.name, file.size, requested, read)

    async def _read(
        self, target: Target, torrent: Torrent, file: TorrentFile, requested: ByteRange, viewer: str | None
    ) -> AsyncGenerator[bytes]:
        await self._retention.watched(torrent.info_hash, target.tracker_id, target.torrent_id)
        whole = self._discovery.needs_whole_torrent(target.tracker_id)
        chunks = self._engine.read(torrent, file.index, requested.start, requested.end, whole=whole)
        position = requested.start
        try:
            async with aclosing(chunks):
                async for chunk in chunks:
                    if viewer is not None and position == 0:
                        self._preloader.load_end(torrent, file)
                    position += len(chunk)
                    yield chunk
        finally:
            # Players often ask for a few megabytes at a time, or leave when their buffer is full.
            if viewer is not None:
                self._watched_until(viewer, torrent, file, position, position - requested.start)

    def _watched_until(
        self, viewer: str, torrent: Torrent, file: TorrentFile, position: int, read: int
    ) -> None:
        """Prepares the next episode when nothing more has to be downloaded for this one."""
        key = (viewer, torrent.info_hash, file.index)
        total = self._read_bytes.pop(key, 0) + read
        self._read_bytes[key] = total
        while len(self._read_bytes) > _MAX_REMEMBERED:
            del self._read_bytes[next(iter(self._read_bytes))]
        # Looking into a video, or reading the index at its end, is not watching.
        is_watched = total >= max(_MIN_WATCHED_BYTES, file.size // 20)
        if is_watched and self._engine.has_rest(torrent, file.index, position):
            self._preloader.load_following(torrent, file)
