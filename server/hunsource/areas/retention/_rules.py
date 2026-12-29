"""What may be deleted, and when? Pure functions that can be tested on their own."""

import re
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import datetime, timedelta

from pydantic import BaseModel, ConfigDict, Field

from hunsource.core.sizes import GIB

# A new download can show up late on the tracker's list. Until it has been there, its absence proves nothing.
_UNTIL_LISTED = timedelta(days=3)
# The first letters of the units, the way the trackers write them in Hungarian and English.
_UNITS = {
    "week": timedelta(weeks=1),
    "day": timedelta(days=1),
    "hour": timedelta(hours=1),
    "minute": timedelta(minutes=1),
}
_LENGTH = re.compile(
    r"\s*(\d{1,5})\s*"
    r"(?:(?P<week>hét|hete?|weeks?|w)|(?P<day>nap|days?|d)|(?P<hour>óra|ó|hours?|h)"
    r"|(?P<minute>perc|p|minutes?|mins?|m))(?![^\W\d_])[,.]?\s*",
    re.IGNORECASE,
)


class Policy(BaseModel):
    """While the tracker still requires seeding, a torrent is kept regardless."""

    model_config = ConfigDict(frozen=True)

    # After it was last watched. 0: only as long as it has to be seeded; `None`: until it is deleted by hand.
    keep_days: int | None = Field(default=0, ge=0, le=3650)
    # Above this, torrents not watched for longer may go earlier.
    max_storage_gb: int | None = Field(default=None, ge=1, le=1_000_000)
    # Deleting happens once a day, at this hour by the local clock.
    cleanup_hour: int = Field(default=4, ge=0, le=23)


def read_length(text: str) -> timedelta | None:
    """How long e.g. "1 nap 2 óra" or "27ó 2p" is; none if any part of it is not clear."""
    total, place = timedelta(), 0
    while place < len(text):
        if (part := _LENGTH.match(text, place)) is None or part.lastgroup is None:
            return None
        total += int(part[1]) * _UNITS[part.lastgroup]
        place = part.end()
    return total or None


@dataclass(frozen=True, slots=True)
class Candidate:
    info_hash: str
    name: str
    size: int
    tracker_id: str
    torrent_id: str
    watched_at: datetime
    was_listed: bool  # the tracker has told about it since then
    has_user_quota: bool = False  # its owner has a storage limit, so free space once seeding is settled


def is_listed_by_now(watched_at: datetime, now: datetime, *, was_listed: bool) -> bool:
    """Whether a torrent that is not on the tracker's list really does not have to be seeded."""
    return was_listed or now - watched_at >= _UNTIL_LISTED


def due_at(
    watched_at: datetime, policy: Policy, *, was_listed: bool, has_user_quota: bool = False
) -> datetime | None:
    """From when it may be deleted, if the tracker does not require seeding it; `None`: not by its age."""
    if has_user_quota:
        return watched_at + _shortest_stay(was_listed)
    if policy.keep_days is None:
        return None
    return watched_at + max(timedelta(days=policy.keep_days), _shortest_stay(was_listed))


def next_cleanup(after: datetime, policy: Policy) -> datetime:
    """The first daily cleanup later than the given moment. Both are local times."""
    today = after.replace(hour=policy.cleanup_hour, minute=0, second=0, microsecond=0)
    return today if today > after else today + timedelta(days=1)


def choose(candidates: Iterable[Candidate], stored: int, now: datetime, policy: Policy) -> list[Candidate]:
    """What to delete, least recently watched first. `stored` is the size of all torrents on disk."""
    limit = policy.max_storage_gb * GIB if policy.max_storage_gb else None
    chosen: list[Candidate] = []
    for candidate in sorted(candidates, key=lambda candidate: candidate.watched_at):
        due = due_at(
            candidate.watched_at,
            policy,
            was_listed=candidate.was_listed,
            has_user_quota=candidate.has_user_quota,
        )
        is_full = limit is not None and stored > limit
        may_go = now - candidate.watched_at >= _shortest_stay(candidate.was_listed)
        if (due is not None and now >= due) or (is_full and may_go):
            chosen.append(candidate)
            stored -= candidate.size
    return chosen


def _shortest_stay(was_listed: bool) -> timedelta:
    return timedelta(0) if was_listed else _UNTIL_LISTED
