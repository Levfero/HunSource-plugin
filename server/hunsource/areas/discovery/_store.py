from datetime import datetime

from sqlalchemy.orm import Mapped, mapped_column

from hunsource.core.db import Table


class TrackerAccountRow(Table):
    __tablename__ = "tracker_accounts"

    tracker_id: Mapped[str] = mapped_column(primary_key=True)
    username: Mapped[str]
    password: Mapped[str]
    totp_secret: Mapped[str | None]
    whole_torrents: Mapped[bool | None]  # none: as the tracker's rules say
    heeds_owed: Mapped[bool] = mapped_column(default=True)  # what has to be seeded is not deleted
    cookie: Mapped[str | None] = mapped_column(default=None)  # instead of a password, see `Credentials`
    user_agent: Mapped[str | None] = mapped_column(default=None)


class TracksRow(Table):
    """The languages from a torrent's details page. They never change, so they are only asked for once."""

    __tablename__ = "tracks"

    tracker_id: Mapped[str] = mapped_column(primary_key=True)
    torrent_id: Mapped[str] = mapped_column(primary_key=True)
    audio: Mapped[str]  # codes separated by spaces
    subtitles: Mapped[str]


class TorrentFileRow(Table):
    """A downloaded .torrent file. Playback links refer to it, so it has to outlive the search by far."""

    __tablename__ = "torrent_files"

    tracker_id: Mapped[str] = mapped_column(primary_key=True)
    torrent_id: Mapped[str] = mapped_column(primary_key=True)
    data: Mapped[bytes]
    used_at: Mapped[datetime]  # last found or played, to the day
    imdb_id: Mapped[str | None] = mapped_column(default=None)
