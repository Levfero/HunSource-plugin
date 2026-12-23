"""What is kept in memory. Everything here has a limit, so it cannot grow for ever."""

import asyncio
import time
from collections import OrderedDict
from collections.abc import Awaitable, Callable, Hashable


class Latest[K: Hashable, V](OrderedDict[K, V]):
    """Only remembers what was set last: with too many entries the oldest one is forgotten.

    Not a plain `dict`: its `update`, `setdefault` and `|=` would write past `__setitem__`, without a limit.
    """

    def __init__(self, max_entries: int) -> None:
        super().__init__()
        self._max_entries = max_entries

    def __setitem__(self, key: K, value: V) -> None:
        super().__setitem__(key, value)
        self.move_to_end(key)
        if len(self) > self._max_entries:
            self.popitem(last=False)


class Cache[K: Hashable, V]:
    """Limited in size and time, and merges loads of the same key."""

    def __init__(self, *, max_entries: int, ttl_seconds: float, stale_seconds: float = 0) -> None:
        """For `stale_seconds` after a value expires it is still returned, while it is loaded again."""
        self._max_entries = max_entries
        self._ttl = ttl_seconds
        self._stale = stale_seconds
        self._entries: OrderedDict[K, tuple[float, V]] = OrderedDict()
        self._loading: dict[K, asyncio.Task[V]] = {}

    async def get(
        self,
        key: K,
        load: Callable[[], Awaitable[V]],
        *,
        keep: Callable[[V], bool] = lambda _: True,
        fresh: bool = False,
    ) -> V:
        """The stored value, or the result of `load`. Errors are not stored, only passed on.

        `keep` decides whether a result is worth storing. `fresh` does not accept an expired value.
        Cancelling one waiting caller does not stop the shared load.
        """
        entry = self._entries.get(key)
        now = time.monotonic()
        if entry and now < entry[0]:
            self._entries.move_to_end(key)
            return entry[1]
        task = self._loading.get(key)
        if task is None:
            task = asyncio.create_task(self._load(key, load, keep))
            self._loading[key] = task
            task.add_done_callback(_retrieve_exception)
        if entry and not fresh and now < entry[0] + self._stale:
            return entry[1]
        return await asyncio.shield(task)

    def peek(self, key: K) -> V | None:
        """What is stored, even if it is old. Loads nothing."""
        entry = self._entries.get(key)
        return entry[1] if entry else None

    def forget(self, key: K) -> None:
        """The next caller loads it again."""
        self._entries.pop(key, None)

    def is_expired(self, key: K) -> bool:
        """Whether there is a value, but an old one."""
        entry = self._entries.get(key)
        return entry is not None and time.monotonic() >= entry[0]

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
