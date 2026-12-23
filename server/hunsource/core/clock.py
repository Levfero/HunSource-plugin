"""Times from the database have no time zone. They are in UTC, unless they are called local."""

from datetime import UTC, datetime
from typing import overload


def utc_now() -> datetime:
    """UTC without a time zone, the way the database stores it."""
    return datetime.now(UTC).replace(tzinfo=None)


@overload
def with_zone(utc: datetime) -> datetime: ...
@overload
def with_zone(utc: datetime | None) -> datetime | None: ...
def with_zone(utc: datetime | None) -> datetime | None:
    """The same moment for the outside world, which could not know that it is in UTC."""
    return utc.replace(tzinfo=UTC) if utc else None


def to_local(utc: datetime) -> datetime:
    """The same moment by the clock on the wall; the `TZ` environment variable tells where that is."""
    return with_zone(utc).astimezone().replace(tzinfo=None)


def to_utc(local: datetime) -> datetime:
    return local.astimezone(UTC).replace(tzinfo=None)
