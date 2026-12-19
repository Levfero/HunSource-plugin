"""What may be deleted, and when? Pure functions that can be tested on their own."""

from collections.abc import Iterable
from dataclasses import dataclass
from datetime import datetime, timedelta

from pydantic import BaseModel, ConfigDict, Field

# Somebody may want to watch the rest of it tomorrow.
_AFTER_WATCHING = timedelta(days=1)
# A new download can show up late on the tracker's list. Until it has been there, its absence proves nothing.
_UNTIL_LISTED = timedelta(days=3)


class Policy(BaseModel):
    """While the tracker still requires seeding, a torrent is kept regardless."""

    model_config = ConfigDict(frozen=True)

    # After it was last watched. 0: only as long as it has to be seeded; `None`: until it is deleted by hand.
    keep_days: int | None = Field(default=14, ge=0, le=3650)
    # Above this, torrents not watched for longer may go earlier.
    max_storage_gb: int | None = Field(default=None, ge=1, le=1_000_000)


@dataclass(frozen=True, slots=True)
class Candidate:
    info_hash: str
    name: str
    size: int
    tracker_id: str
    torrent_id: str
    watched_at: datetime
    was_owed: bool  # the tracker has had it on its list since then


def is_listed_by_now(watched_at: datetime, now: datetime, *, was_owed: bool) -> bool:
    """Whether a torrent that is not on the tracker's list really does not have to be seeded."""
    return was_owed or now - watched_at >= _UNTIL_LISTED


def due_at(watched_at: datetime, policy: Policy, *, was_owed: bool) -> datetime | None:
    """From when it may be deleted, if the tracker does not require seeding it; `None`: not by its age."""
    if policy.keep_days is None:
        return None
    return watched_at + max(timedelta(days=policy.keep_days), _shortest_stay(was_owed))


def choose(candidates: Iterable[Candidate], stored: int, now: datetime, policy: Policy) -> list[Candidate]:
    """What to delete, least recently watched first. `stored` is the size of all torrents on disk."""
    limit = policy.max_storage_gb * 1024**3 if policy.max_storage_gb else None
    chosen: list[Candidate] = []
    for candidate in sorted(candidates, key=lambda candidate: candidate.watched_at):
        due = due_at(candidate.watched_at, policy, was_owed=candidate.was_owed)
        is_full = limit is not None and stored > limit
        may_go = now - candidate.watched_at >= _shortest_stay(candidate.was_owed)
        if (due is not None and now >= due) or (is_full and may_go):
            chosen.append(candidate)
            stored -= candidate.size
    return chosen


def _shortest_stay(was_owed: bool) -> timedelta:
    return _AFTER_WATCHING if was_owed else _UNTIL_LISTED
