import logging
from collections.abc import Awaitable, Callable, Collection
from functools import partial

from hunsource.areas.discovery import SUBTITLE_EXTENSIONS, Discovery, Findings, Source
from hunsource.areas.playback import Media, Playback
from hunsource.areas.subtitles._ass import TooLargeError, ass_to_vtt
from hunsource.areas.subtitles._encoding import FIRST_CHOICE, second_choice
from hunsource.areas.subtitles._offers import Offer, offers
from hunsource.core.cache import Cache
from hunsource.core.errors import InvalidRequest

logger = logging.getLogger(__name__)

_MAX_STYLED_BYTES = 256 * 1024 * 1024
_MAX_CONVERTED_CHARS = 16 * 1024 * 1024
# Larger files are passed on as they are, because only the beginning is needed to start playback.
_MAX_TEXT_BYTES = 8 * 1024 * 1024
_MAX_STORED_BYTES = 2 * 1024 * 1024


class Subtitles:
    def __init__(self, discovery: Discovery, playback: Playback) -> None:
        self._discovery = discovery
        self._playback = playback
        self._texts: Cache[tuple[str, bool], bytes] = Cache(max_entries=32, ttl_seconds=3600)

    def offers(self, source: Source, findings: Findings, *, may_borrow: bool) -> list[Offer]:
        return offers(source, findings.sources, self._can_lend if may_borrow else None)

    def _can_lend(self, source: Source) -> bool:
        # Where the whole torrent has to be downloaded, a subtitle would cost gigabytes.
        return not self._discovery.needs_whole_torrent(source.tracker_id)

    async def open(
        self,
        token: str,
        file_name: str,
        range_header: str | None,
        *,
        viewer: str,
        may_borrow: bool,
        max_storage_gb: int | None = None,
        allowed_trackers: Collection[str] | None = None,
        uses_cloud: bool = True,
    ) -> bytes | Media:
        """The subtitle as UTF-8 text; a very large one as a file. The name asked for decides the format."""
        reopen = partial(
            self._playback.open,
            token,
            started_by=viewer,
            allowed_trackers=allowed_trackers,
            uses_cloud=uses_cloud,
        )
        media = await reopen(range_header, max_storage_gb=max_storage_gb)
        name = media.name.lower()
        if not name.endswith(SUBTITLE_EXTENSIONS):
            raise InvalidRequest("Ez a fájl nem felirat.")
        await self._playback.check_subtitle(token, viewer, may_borrow=may_borrow)
        convert = file_name.lower().endswith(".vtt") and not name.endswith((".vtt", ".srt"))
        if not convert and media.size > _MAX_TEXT_BYTES:
            return media
        if convert and media.size > _MAX_STYLED_BYTES:
            raise InvalidRequest("A felirat túl nagy az átalakításhoz.")
        whole = partial(reopen, None)
        return await self._texts.get(
            (token, convert),
            lambda: _convert(whole) if convert else _read_text(whole),
            keep=lambda text: len(text) <= _MAX_STORED_BYTES,
        )


async def _read_text(open_whole: Callable[[], Awaitable[Media]]) -> bytes:
    # The player may ask for it before the video, and then this is what starts the torrent.
    media = await open_whole()
    return _decode(b"".join([chunk async for chunk in media.read()])).encode()


async def _convert(open_whole: Callable[[], Awaitable[Media]]) -> bytes:
    media = await open_whole()
    try:
        text = await ass_to_vtt(media.read, _MAX_CONVERTED_CHARS)
    except TooLargeError:
        raise InvalidRequest("A felirat túl nagy az átalakításhoz.") from None
    if "-->" not in text:
        # The viewer only sees that there are no subtitles, so leave a trace of which file it is.
        logger.warning("Az átalakított felirat üres: %s", media.name)
    return text.encode()


def _decode(content: bytes) -> str:
    try:
        return content.decode(FIRST_CHOICE)
    except UnicodeDecodeError:
        return content.decode(second_choice(content), errors="replace")
