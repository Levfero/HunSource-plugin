"""What may be deleted? A pure function that can be tested on its own."""

from collections.abc import Iterable
from dataclasses import dataclass
from datetime import datetime, timedelta

from pydantic import BaseModel, ConfigDict, Field

# Nothing may be deleted before this: a new download can show up late on the tracker's list.
ALWAYS_KEEP = timedelta(days=3)


class Policy(BaseModel):
    """While the tracker still requires seeding, a torrent is kept regardless."""

    model_config = ConfigDict(frozen=True)

    keep_days: int = Field(default=14, ge=ALWAYS_KEEP.days, le=3650)  # after it was last watched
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


def choose(candidates: Iterable[Candidate], stored: int, now: datetime, policy: Policy) -> list[Candidate]:
    """What to delete, least recently watched first. `stored` is the size of all torrents on disk."""
    keep = timedelta(days=policy.keep_days)
    limit = policy.max_storage_gb * 1024**3 if policy.max_storage_gb else None
    chosen: list[Candidate] = []
    for candidate in sorted(candidates, key=lambda candidate: candidate.watched_at):
        age = now - candidate.watched_at
        full = limit is not None and stored > limit
        if age >= ALWAYS_KEEP and (age >= keep or full):
            chosen.append(candidate)
            stored -= candidate.size
    return chosen
