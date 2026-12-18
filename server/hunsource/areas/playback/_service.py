from collections.abc import AsyncGenerator, Collection
from contextlib import aclosing
from dataclasses import dataclass

from hunsource.areas.discovery import Discovery, Source
from hunsource.areas.engine import Engine, Torrent, TorrentFile, read_torrent
from hunsource.areas.playback._history import History
from hunsource.areas.playback._links import LinkSigner, Target
from hunsource.areas.playback._ranges import ByteRange, parse_range
from hunsource.areas.retention import Retention
from hunsource.core.db import Database
from hunsource.core.errors import NotFound

_WAIT_FOR_START_SECONDS = 0.4


@dataclass(frozen=True, slots=True)
class Media:
    """A file that can be served, and the range requested from it."""

    name: str
    size: int
    range: ByteRange
    _torrent: Torrent
    _file: TorrentFile
    _target: Target
    _whole_torrent: bool
    _engine: Engine
    _retention: Retention

    async def read(self) -> AsyncGenerator[bytes]:
        """The requested part of the file. Only this starts the download; opening the link does not."""
        await self._retention.watched(
            self._torrent.info_hash, self._target.tracker_id, self._target.torrent_id
        )
        chunks = self._engine.read(
            self._torrent, self._file.index, self.range.start, self.range.end, whole=self._whole_torrent
        )
        async with aclosing(chunks):
            async for chunk in chunks:
                yield chunk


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
        return Media(
            name=file.name,
            size=file.size,
            range=requested,
            _torrent=torrent,
            _file=file,
            _target=target,
            _whole_torrent=self._discovery.needs_whole_torrent(target.tracker_id),
            _engine=self._engine,
            _retention=self._retention,
        )
