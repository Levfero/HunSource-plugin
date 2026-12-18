"""Az egyetlen gyorsítótár-típus: méret- és időkorlátos, és az azonos kulcsú betöltéseket összevonja."""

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

    async def get(self, key: K, load: Callable[[], Awaitable[V]]) -> V:
        """A tárolt érték, vagy a `load` eredménye. Hibát nem tárol; a várakozók ugyanazt a hibát kapják.

        Egy várakozó megszakadása a közös betöltést nem állítja le.
        """
        entry = self._entries.get(key)
        if entry and time.monotonic() < entry[0]:
            self._entries.move_to_end(key)
            return entry[1]
        task = self._loading.get(key)
        if task is None:
            task = asyncio.create_task(self._load(key, load))
            self._loading[key] = task
            task.add_done_callback(_retrieve_exception)
        return await asyncio.shield(task)

    async def _load(self, key: K, load: Callable[[], Awaitable[V]]) -> V:
        try:
            value = await load()
            self._entries[key] = (time.monotonic() + self._ttl, value)
            self._entries.move_to_end(key)
            while len(self._entries) > self._max_entries:
                self._entries.popitem(last=False)
            return value
        finally:
            del self._loading[key]


def _retrieve_exception(task: asyncio.Task[object]) -> None:
    """Ha minden várakozó megszakadt, a hibát akkor is fel kell venni, különben az asyncio figyelmeztet."""
    if not task.cancelled():
        task.exception()
