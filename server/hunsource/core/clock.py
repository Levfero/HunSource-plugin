"""Times have no time zone anywhere in the program. They are in UTC, unless they are called local."""

from datetime import UTC, datetime


def utc_now() -> datetime:
    """UTC without a time zone, the way the database stores it."""
    return datetime.now(UTC).replace(tzinfo=None)


def to_local(utc: datetime) -> datetime:
    """The same moment by the clock on the wall; the `TZ` environment variable tells where that is."""
    return utc.replace(tzinfo=UTC).astimezone().replace(tzinfo=None)


def to_utc(local: datetime) -> datetime:
    return local.astimezone(UTC).replace(tzinfo=None)
