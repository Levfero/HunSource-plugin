from datetime import datetime

from sqlalchemy.orm import Mapped, mapped_column

from stremhu.core.db import Table


class WatchedTorrentRow(Table):
    """Honnan származik, és mikor nézték utoljára. A tracker annak felel meg, amelyiknél a torrent seedel."""

    __tablename__ = "watched_torrents"

    info_hash: Mapped[str] = mapped_column(primary_key=True)
    tracker_id: Mapped[str]
    torrent_id: Mapped[str]
    watched_at: Mapped[datetime]  # UTC, időzóna nélkül, mert az SQLite nem tárolja
