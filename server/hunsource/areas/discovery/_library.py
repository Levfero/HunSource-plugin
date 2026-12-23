"""What the server keeps of torrents: their .torrent files, and the languages from their details pages."""

from collections.abc import Collection
from dataclasses import dataclass, field
from datetime import datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from hunsource.areas.discovery._store import TorrentFileRow, TracksRow
from hunsource.areas.discovery._tracks import Tracks
from hunsource.areas.engine import read_torrent
from hunsource.core.clock import utc_now
from hunsource.core.db import Database
from hunsource.core.errors import NotFound

type Key = tuple[str, str]  # the tracker, and the torrent there

_USE_IS_NOTED_AFTER = timedelta(days=1)


@dataclass(frozen=True, slots=True)
class StoredFile:
    data: bytes = field(repr=False)  # the .torrent file
    imdb_id: str | None


class Library:
    def __init__(self, db: Database) -> None:
        self._db = db

    async def find(self, key: Key, *, imdb_id: str | None = None) -> StoredFile | None:
        """Also notes that it is in use, and what it is about if that was not known yet."""

        def work(session: Session) -> StoredFile | None:
            row = session.get(TorrentFileRow, key)
            if row is None:
                return None
            if (now := utc_now()) - row.used_at > _USE_IS_NOTED_AFTER:
                row.used_at = now
            if imdb_id and not row.imdb_id:
                row.imdb_id = imdb_id
            return StoredFile(row.data, row.imdb_id)

        return await self._db.run(work)

    async def get(self, key: Key) -> StoredFile:
        if (found := await self.find(key)) is None:
            raise NotFound("Ez a torrent már nem érhető el, keresd meg újra.")
        return found

    async def save(self, key: Key, data: bytes, *, imdb_id: str | None = None) -> None:
        read_torrent(data)  # do not store a broken file
        tracker_id, torrent_id = key
        await self._db.save(
            TorrentFileRow(
                tracker_id=tracker_id, torrent_id=torrent_id, data=data, used_at=utc_now(), imdb_id=imdb_id
            )
        )

    async def forget_unused(self, before: datetime, *, keep: Collection[Key]) -> int:
        """Deletes what was not needed since then, except for the given torrents. Returns how many it was."""

        def work(session: Session) -> int:
            rows = session.execute(
                select(TorrentFileRow.tracker_id, TorrentFileRow.torrent_id).where(
                    TorrentFileRow.used_at < before
                )
            )
            unused = [key for row in rows if (key := (row.tracker_id, row.torrent_id)) not in keep]
            for table in (TorrentFileRow, TracksRow):
                for key in unused:
                    if row := session.get(table, key):
                        session.delete(row)
            return len(unused)

        return await self._db.run(work)

    async def tracks(self, keys: Collection[Key]) -> dict[Key, Tracks]:
        """Of the torrents whose details page has already been read."""

        def work(session: Session) -> dict[Key, Tracks]:
            rows = session.query(TracksRow).filter(TracksRow.torrent_id.in_({key[1] for key in keys}))
            found = {
                (row.tracker_id, row.torrent_id): Tracks(
                    tuple(row.audio.split()), tuple(row.subtitles.split())
                )
                for row in rows
            }
            return {key: tracks for key, tracks in found.items() if key in keys}

        return await self._db.run(work)

    async def save_tracks(self, key: Key, tracks: Tracks) -> None:
        tracker_id, torrent_id = key
        await self._db.save(
            TracksRow(
                tracker_id=tracker_id,
                torrent_id=torrent_id,
                audio=" ".join(tracks.audio),
                subtitles=" ".join(tracks.subtitles),
            )
        )
