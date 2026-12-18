"""Mi törölhető? Tiszta függvény, külön tesztelhető."""

from collections.abc import Iterable
from dataclasses import dataclass
from datetime import datetime, timedelta

# Ennyi ideig semmi nem törölhető: a friss letöltés a tracker listáján késve is megjelenhet.
ALWAYS_KEEP = timedelta(days=3)


@dataclass(frozen=True, slots=True)
class Policy:
    keep: timedelta  # ennyi ideig marad meg az utolsó nézés után
    storage_limit: int | None  # bájt; efölött a régebben nézett előbb is mehet


@dataclass(frozen=True, slots=True)
class Candidate:
    info_hash: str
    name: str
    size: int
    tracker_id: str
    torrent_id: str
    watched_at: datetime


def choose(candidates: Iterable[Candidate], stored: int, now: datetime, policy: Policy) -> list[Candidate]:
    """A törlendők a legrégebben nézettől kezdve. `stored`: az összes torrent mérete a lemezen."""
    chosen: list[Candidate] = []
    for candidate in sorted(candidates, key=lambda candidate: candidate.watched_at):
        age = now - candidate.watched_at
        full = policy.storage_limit is not None and stored > policy.storage_limit
        if age >= ALWAYS_KEEP and (age >= policy.keep or full):
            chosen.append(candidate)
            stored -= candidate.size
    return chosen
