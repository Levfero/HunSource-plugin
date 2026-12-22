import logging
from collections.abc import Collection

from hunsource.areas.discovery import SUBTITLE_EXTENSIONS, Discovery, Findings, Source
from hunsource.areas.playback import Media, Playback
from hunsource.areas.subtitles._ass import TooLargeError, ass_to_vtt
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
    ) -> bytes | Media:
        """The subtitle as UTF-8 text; a very large one as a file. The name asked for decides the format."""
        media = await self._playback.open(
            token,
            range_header,
            started_by=viewer,
            max_storage_gb=max_storage_gb,
            allowed_trackers=allowed_trackers,
        )
        name = media.name.lower()
        if not name.endswith(SUBTITLE_EXTENSIONS):
            raise InvalidRequest("Ez a fájl nem felirat.")
        await self._playback.check_subtitle(token, viewer, may_borrow=may_borrow)
        convert = file_name.lower().endswith(".vtt") and not name.endswith((".vtt", ".srt"))
        if not convert and media.size > _MAX_TEXT_BYTES:
            return media
        if convert and media.size > _MAX_STYLED_BYTES:
            raise InvalidRequest("A felirat túl nagy az átalakításhoz.")
        return await self._texts.get(
            (token, convert),
            lambda: self._convert(token, viewer) if convert else self._read_text(token, viewer),
            keep=lambda text: len(text) <= _MAX_STORED_BYTES,
        )

    async def _read_text(self, token: str, viewer: str) -> bytes:
        # The player may ask for it before the video, and then this is what starts the torrent.
        media = await self._playback.open(token, None, started_by=viewer)
        return _decode(b"".join([chunk async for chunk in media.read()])).encode()

    async def _convert(self, token: str, viewer: str) -> bytes:
        media = await self._playback.open(token, None, started_by=viewer)
        try:
            text = await ass_to_vtt(media.read, _MAX_CONVERTED_CHARS)
        except TooLargeError:
            raise InvalidRequest("A felirat túl nagy az átalakításhoz.") from None
        if "-->" not in text:
            # The viewer only sees that there are no subtitles, so leave a trace of which file it is.
            logger.warning("Az átalakított felirat üres: %s", media.name)
        return text.encode()


def _decode(content: bytes) -> str:
    """Older Hungarian subtitles are not UTF-8; players would show wrong accents."""
    is_utf16 = content.startswith((b"\xff\xfe", b"\xfe\xff"))
    try:
        return content.decode("utf-16" if is_utf16 else "utf-8-sig")
    except UnicodeDecodeError:
        return content.decode("cp1250", errors="replace")
