"""Remembers what each user is watching: some players ask for subtitles without saying for which torrent."""

import asyncio
import time
from collections.abc import Collection

type Played = tuple[str, str]  # tracker, torrent

_REMEMBER_SECONDS = 2 * 3600
_JUST_STARTED_SECONDS = 30
_MAX_PER_USER = 20


class Viewers:
    def __init__(self) -> None:
        self._played: dict[str, dict[Played, float]] = {}  # by user; the most recent last
        self._changed = asyncio.Condition()

    async def started(self, user_id: str, played: Played) -> None:
        history = self._played.setdefault(user_id, {})
        history.pop(played, None)
        history[played] = time.monotonic()
        while len(history) > _MAX_PER_USER:
            del history[next(iter(history))]
        async with self._changed:
            self._changed.notify_all()

    async def now_playing(
        self, user_id: str, among: Collection[Played], wait_seconds: float
    ) -> Played | None:
        """The one played last. Waits a little if nothing has just started: the video may be on its way."""
        if self._latest(user_id, among, _JUST_STARTED_SECONDS) is None:
            try:
                async with asyncio.timeout(wait_seconds), self._changed:
                    await self._changed.wait_for(
                        lambda: self._latest(user_id, among, _JUST_STARTED_SECONDS) is not None
                    )
            except TimeoutError:
                pass
        return self._latest(user_id, among, _REMEMBER_SECONDS)

    def _latest(self, user_id: str, among: Collection[Played], seconds: float) -> Played | None:
        oldest = time.monotonic() - seconds
        history = self._played.get(user_id, {})
        return next((p for p, at in reversed(history.items()) if p in among and at >= oldest), None)
