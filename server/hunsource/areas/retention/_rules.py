"""What may be deleted? A pure function that can be tested on its own."""

from collections.abc import Iterable
from dataclasses import dataclass
from datetime import datetime, timedelta

# Nothing may be deleted before this: a new download can show up late on the tracker's list.
ALWAYS_KEEP = timedelta(days=3)


@dataclass(frozen=True, slots=True)
class Policy:
    keep: timedelta  # how long to keep a torrent after it was last watched
    storage_limit: int | None  # in bytes; above it, torrents not watched for longer may go earlier


@dataclass(frozen=True, slots=True)
class Candidate:
    info_hash: str
    name: str
    size: int
    tracker_id: str
    torrent_id: str
    watched_at: datetime


def choose(candidates: Iterable[Candidate], stored: int, now: datetime, policy: Policy) -> list[Candidate]:
    """What to delete, least recently watched first. `stored` is the size of all torrents on disk."""
    chosen: list[Candidate] = []
    for candidate in sorted(candidates, key=lambda candidate: candidate.watched_at):
        age = now - candidate.watched_at
        full = policy.storage_limit is not None and stored > policy.storage_limit
        if age >= ALWAYS_KEEP and (age >= policy.keep or full):
            chosen.append(candidate)
            stored -= candidate.size
    return chosen
