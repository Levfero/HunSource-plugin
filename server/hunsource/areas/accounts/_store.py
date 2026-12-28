from datetime import datetime

from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, mapped_column

from hunsource.core.db import Table


class UserRow(Table):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(unique=True)
    api_key: Mapped[str] = mapped_column(unique=True)
    password_hash: Mapped[str | None]  # without one the user can only use the add-on
    is_admin: Mapped[bool]
    max_streams: Mapped[int | None] = mapped_column(default=None)
    max_age: Mapped[int | None] = mapped_column(default=None)
    max_storage_gb: Mapped[int | None] = mapped_column(default=None)
    allowed_trackers: Mapped[str | None] = mapped_column(default=None)  # comma-separated IDs; none: all
    uses_cloud: Mapped[bool] = mapped_column(default=True)


class SessionRow(Table):
    """A browser where somebody is logged in."""

    __tablename__ = "sessions"

    token_hash: Mapped[str] = mapped_column(primary_key=True)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    expires_at: Mapped[datetime]  # UTC without a time zone, because SQLite does not store it
