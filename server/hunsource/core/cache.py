"""The only cache type: limited in size and time, and merges loads of the same key."""

import asyncio
import time
from collections import OrderedDict
from collections.abc import Awaitable, Callable, Hashable


class Cache[K: Hashable, V]:
    def __init__(self, *, max_entries: int, ttl_seconds: float) -> None:
        self._max_entries = max_entries
        self._ttl = ttl_seconds
        self._entries: OrderedDict[K, tuple[float, V]] = OrderedDict()
        self._loading: dict[K, asyncio.Task[V]] = {}

    async def get(
        self, key: K, load: Callable[[], Awaitable[V]], *, keep: Callable[[V], bool] = lambda _: True
    ) -> V:
        """The stored value, or the result of `load`. Errors are not stored, only passed on.

        `keep` decides whether a result is worth storing.
        Cancelling one waiting caller does not stop the shared load.
        """
        entry = self._entries.get(key)
        if entry and time.monotonic() < entry[0]:
            self._entries.move_to_end(key)
            return entry[1]
        task = self._loading.get(key)
        if task is None:
            task = asyncio.create_task(self._load(key, load, keep))
            self._loading[key] = task
            task.add_done_callback(_retrieve_exception)
        return await asyncio.shield(task)

    async def _load(self, key: K, load: Callable[[], Awaitable[V]], keep: Callable[[V], bool]) -> V:
        try:
            value = await load()
            if not keep(value):
                return value
            self._entries[key] = (time.monotonic() + self._ttl, value)
            self._entries.move_to_end(key)
            while len(self._entries) > self._max_entries:
                self._entries.popitem(last=False)
            return value
        finally:
            del self._loading[key]


def _retrieve_exception(task: asyncio.Task[object]) -> None:
    """If every caller was cancelled, the error must still be retrieved, or asyncio prints a warning."""
    if not task.cancelled():
        task.exception()
