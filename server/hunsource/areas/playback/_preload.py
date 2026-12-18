"""Downloads in advance what the player is going to need soon.

It reads the file like a player would, only in the background and without using the result. This way
everything that the engine does for a viewer also works for this.
"""

import asyncio
import logging
import time
from contextlib import aclosing

from hunsource.areas.discovery import following_episode
from hunsource.areas.engine import Engine, Torrent, TorrentFile
from hunsource.core.log import describe

logger = logging.getLogger(__name__)

# Players read the index at the end of the file before they start.
_END_BYTES = 1024 * 1024
_BEGINNING_BYTES = 12 * 1024 * 1024
_MAX_SUBTITLE_BYTES = 2 * 1024 * 1024
_TIMEOUT_SECONDS = 120
_AGAIN_AFTER_SECONDS = 10 * 60


class Preloader:
    def __init__(self, engine: Engine) -> None:
        self._engine = engine
        self._started: dict[tuple[str, str, int], float] = {}
        self._tasks: set[asyncio.Task[None]] = set()

    async def close(self) -> None:
        for task in self._tasks:
            task.cancel()
        await asyncio.gather(*self._tasks, return_exceptions=True)

    def load_end(self, torrent: Torrent, video: TorrentFile) -> None:
        """The end of the video that has just been started."""
        if self._is_new("end", torrent, video):
            self._start(torrent, [(video, *_end(video))])

    def load_following(self, torrent: Torrent, video: TorrentFile) -> None:
        """The beginning and the end of the next episode, if it is in the same torrent.

        Never starts another torrent: that one would have to be seeded too.
        """
        if not self._is_new("following", torrent, video):
            return
        if not (files := following_episode(torrent, video)):
            return
        following, *subtitles = files
        parts = [
            (subtitle, 0, subtitle.size - 1) for subtitle in subtitles if subtitle.size <= _MAX_SUBTITLE_BYTES
        ]
        beginning = (following, 0, min(_BEGINNING_BYTES, following.size) - 1)
        self._start(torrent, [*parts, (following, *_end(following)), beginning])

    def _is_new(self, what: str, torrent: Torrent, video: TorrentFile) -> bool:
        """Players may send a request for every few megabytes; one of them is enough to start this."""
        key, now = (what, torrent.info_hash, video.index), time.monotonic()
        self._started = {k: at for k, at in self._started.items() if now - at < _AGAIN_AFTER_SECONDS}
        if key in self._started:
            return False
        self._started[key] = now
        return True

    def _start(self, torrent: Torrent, parts: list[tuple[TorrentFile, int, int]]) -> None:
        task = asyncio.create_task(self._load(torrent, parts), name="preload")
        self._tasks.add(task)
        task.add_done_callback(self._tasks.discard)

    async def _load(self, torrent: Torrent, parts: list[tuple[TorrentFile, int, int]]) -> None:
        try:
            async with asyncio.timeout(_TIMEOUT_SECONDS):
                for file, start, end in parts:
                    async with aclosing(self._engine.read(torrent, file.index, start, end)) as chunks:
                        async for _ in chunks:
                            pass
        except Exception as error:
            # The player will ask for it anyway.
            logger.info("Az előtöltés nem sikerült: %s", describe(error))


def _end(video: TorrentFile) -> tuple[int, int]:
    return max(video.size - _END_BYTES, 0), video.size - 1
