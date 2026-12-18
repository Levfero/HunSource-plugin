from datetime import datetime

from sqlalchemy.orm import Mapped, mapped_column

from hunsource.core.db import Table


class WatchedRow(Table):
    """The last time a user watched something from a torrent."""

    __tablename__ = "watched"

    user_id: Mapped[str] = mapped_column(primary_key=True)
    info_hash: Mapped[str] = mapped_column(primary_key=True)
    watched_at: Mapped[datetime]  # UTC without a time zone, because SQLite does not store it
