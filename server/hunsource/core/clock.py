from datetime import UTC, datetime


def utc_now() -> datetime:
    """UTC without a time zone, the way the database stores it."""
    return datetime.now(UTC).replace(tzinfo=None)
