"""The last item of the stream list: how much space is left, and whether the trackers work."""

from hunsource.areas.accounts import User
from hunsource.areas.discovery import Discovery
from hunsource.areas.retention import Retention
from hunsource.core.sizes import GIB, shown
from hunsource.core.texts import Language, Text

_BAR_LENGTH = 10


async def describe_storage(user: User, retention: Retention, discovery: Discovery, language: Language) -> str:
    """The user's own limit counts if there is one, then that of the server, then the disk."""
    lines = [(await _space(user, retention)).to(language)]
    if trackers := _trackers(user, discovery):
        lines.append(trackers)
    return "\n".join(lines)


async def _space(user: User, retention: Retention) -> Text:
    if user.max_storage_gb is not None:
        used, limit = retention.used_bytes(user.id), user.max_storage_gb * GIB
        return _limited(used, limit, left=limit - used)
    used, free = retention.total_used_bytes(), retention.free_space()
    if (max_storage_gb := (await retention.policy()).max_storage_gb) is not None:
        limit = max_storage_gb * GIB
        return _limited(used, limit, left=min(free, limit - used))
    return Text(
        "🟢 {free} szabad a szerveren\n📦 {used} letöltött torrent", free=shown(free), used=shown(used)
    )


def _limited(used: int, limit: int, *, left: int) -> Text:
    percent = min(100, used * 100 // max(limit, 1))
    filled = round(percent * _BAR_LENGTH / 100)
    return Text(
        "{bar} {pct}%\n📦 {used} / {limit} · {dot} {left} szabad",
        bar="▓" * filled + "░" * (_BAR_LENGTH - filled),
        pct=percent,
        used=shown(used),
        limit=shown(limit),
        dot="🔴" if percent >= 95 else "🟡" if percent >= 75 else "🟢",
        left=shown(max(0, left)),
    )


def _trackers(user: User, discovery: Discovery) -> str:
    return " · ".join(
        f"{'🔴' if tracker.problem else '🟢'} {tracker.name}"
        for tracker in discovery.trackers()
        if tracker.username is not None and user.allows_tracker(tracker.id)
    )
