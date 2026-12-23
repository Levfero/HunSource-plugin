"""Work in the background. Every task has an owner, who ends it before the program stops."""

import asyncio
from collections.abc import Awaitable, Callable, Coroutine
from logging import Logger
from typing import Any

from hunsource.core.log import describe


async def cancel(*tasks: asyncio.Task[Any] | None) -> None:
    """Stops them, and waits until they have really ended."""
    running = [task for task in tasks if task]
    for task in running:
        task.cancel()
    await asyncio.gather(*running, return_exceptions=True)


async def repeat(
    work: Callable[[], Awaitable[object]], *, first: float, every: float, logger: Logger, failure: str
) -> None:
    """Does the work after `first` seconds, then again and again. A failure must not be the last time."""
    await asyncio.sleep(first)
    while True:
        try:
            await work()
        except Exception as error:
            logger.error("%s: %s", failure, describe(error))
        await asyncio.sleep(every)


class Background:
    """Tasks that end by themselves. asyncio only holds them weakly, so without this they could disappear."""

    def __init__(self) -> None:
        self._tasks: set[asyncio.Task[Any]] = set()

    def __len__(self) -> int:
        return len(self._tasks)

    def start[T](self, work: Coroutine[Any, Any, T], name: str | None = None) -> asyncio.Task[T]:
        task = asyncio.create_task(work, name=name)
        self._tasks.add(task)
        task.add_done_callback(self._tasks.discard)
        return task

    async def finish(self) -> None:
        """Waits for what is still running."""
        await asyncio.gather(*self._tasks, return_exceptions=True)

    async def close(self) -> None:
        await cancel(*self._tasks)
