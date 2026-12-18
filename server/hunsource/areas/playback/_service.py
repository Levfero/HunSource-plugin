from collections.abc import AsyncGenerator
from contextlib import aclosing
from dataclasses import dataclass

from hunsource.areas.discovery import Discovery, Source
from hunsource.areas.engine import Engine, Torrent, TorrentFile, read_torrent
from hunsource.areas.playback._links import LinkSigner, Target
from hunsource.areas.playback._ranges import ByteRange, parse_range
from hunsource.areas.retention import Retention
from hunsource.core.errors import NotFound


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


class Playback:
    def __init__(self, discovery: Discovery, engine: Engine, retention: Retention, signing_key: str) -> None:
        self._discovery = discovery
        self._engine = engine
        self._retention = retention
        self._links = LinkSigner(signing_key)

    def token(self, source: Source) -> str:
        return self._links.sign(Target(source.tracker_id, source.torrent_id, source.file.index))

    async def open(self, token: str, range_header: str | None) -> Media:
        target = self._links.read(token)
        torrent = read_torrent(await self._discovery.torrent_file(target.tracker_id, target.torrent_id))
        if not 0 <= target.file_index < len(torrent.files):
            raise NotFound("A torrentben nincs ilyen fájl.")
        file = torrent.files[target.file_index]
        return Media(
            name=file.name,
            size=file.size,
            range=parse_range(range_header, file.size),
            _torrent=torrent,
            _file=file,
            _target=target,
            _whole_torrent=self._discovery.needs_whole_torrent(target.tracker_id),
            _engine=self._engine,
            _retention=self._retention,
        )
