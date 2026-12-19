from datetime import datetime

from sqlalchemy.orm import Mapped, mapped_column

from hunsource.core.db import Table


class WatchedTorrentRow(Table):
    """Where a torrent came from and when it was last watched. The tracker is the one it is seeded on."""

    __tablename__ = "watched_torrents"

    info_hash: Mapped[str] = mapped_column(primary_key=True)
    tracker_id: Mapped[str]
    torrent_id: Mapped[str]
    watched_at: Mapped[datetime]  # UTC without a time zone, because SQLite does not store it
    is_kept: Mapped[bool] = mapped_column(default=False)  # never deleted by itself
    # Since it was last watched, the tracker has had it on the list of what has to be seeded.
    was_owed: Mapped[bool] = mapped_column(default=False)
