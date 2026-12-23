"""Converts ASS/SSA subtitles to WebVTT while they are being read.

The whole file is never in memory: animated signs can make it tens of megabytes long.
"""

import asyncio
import codecs
import re
from collections.abc import AsyncGenerator, Callable
from contextlib import aclosing

from hunsource.areas.subtitles._encoding import FIRST_CHOICE, MARK_BYTES, second_choice
from hunsource.areas.subtitles._pieces import Pieces, find_piece

_TAGS = re.compile(r"\{.*?\}")
# \p1 and above turns drawing on, \p0 turns it off; \pos and \pbo are something else.
_DRAWING = re.compile(r"\\p(\d+)")
_TIME = re.compile(r"(\d+):(\d{1,2}):(\d{1,2})(?:[.:](\d{1,3}))?")
# The event loop gets a turn after this many bytes.
_SLICE_BYTES = 32 * 1024


class TooLargeError(Exception):
    """The result would not fit in the given size."""


async def ass_to_vtt(open_chunks: Callable[[], AsyncGenerator[bytes]], max_chars: int) -> str:
    """`open_chunks` starts reading the file, and is called again if it turns out not to be UTF-8."""
    try:
        return await _convert(open_chunks, max_chars, FIRST_CHOICE, "strict")
    except UnicodeDecodeError:
        encoding = second_choice(await _beginning(open_chunks))
        return await _convert(open_chunks, max_chars, encoding, "replace")


async def _beginning(open_chunks: Callable[[], AsyncGenerator[bytes]]) -> bytes:
    beginning = b""
    async with aclosing(open_chunks()) as chunks:
        async for chunk in chunks:
            beginning += chunk
            if len(beginning) >= MARK_BYTES:
                break
    return beginning


async def _convert(
    open_chunks: Callable[[], AsyncGenerator[bytes]], max_chars: int, encoding: str, errors: str
) -> str:
    decoder = codecs.getincrementaldecoder(encoding)(errors)
    cues = _Cues()
    unfinished_line = ""
    async with aclosing(open_chunks()) as chunks:
        async for chunk in chunks:
            for start in range(0, len(chunk), _SLICE_BYTES):
                text = unfinished_line + decoder.decode(chunk[start : start + _SLICE_BYTES])
                lines, _, unfinished_line = text.rpartition("\n")
                cues.read(lines)
                if cues.size + len(unfinished_line) > max_chars:
                    raise TooLargeError
                await asyncio.sleep(0)
    cues.read(unfinished_line + decoder.decode(b"", final=True))
    return await asyncio.to_thread(cues.as_vtt)


class _Cues:
    def __init__(self) -> None:
        self._cues: list[tuple[str, str, str]] = []  # start, end, text
        self._last_by_text: dict[str, int] = {}
        self._pieces = Pieces()
        self._in_events = False
        self._size = 0

    @property
    def size(self) -> int:
        return self._size + self._pieces.size

    def read(self, lines: str) -> None:
        for line in map(str.strip, lines.splitlines()):
            if line.startswith("[") and line.endswith("]"):
                self._in_events = line.lower() == "[events]"
            elif self._in_events and line.lower().startswith("dialogue:"):
                fields = line.split(",", 9)
                if len(fields) == 10 and (text := _plain_text(fields[9])):
                    start, end = _time(fields[1]), _time(fields[2])
                    if piece := find_piece(
                        fields[3], text, fields[9], is_effect=fields[8].strip().lower() == "fx"
                    ):
                        self._pieces.add(piece, start, end)
                    else:
                        self._add(start, end, text)
                        self._pieces.add_whole(fields[3], text, start, end)

    def _add(self, start: str, end: str, text: str) -> None:
        """Extends the previous cue with the same text if they touch.

        Styled signs are described in several layers, with a line for every frame. Without the styling these
        would only be copies on top of each other.
        """
        index = self._last_by_text.get(text)
        if index is not None:
            previous_start, previous_end, _ = self._cues[index]
            if previous_start <= start <= previous_end:
                self._cues[index] = (previous_start, max(previous_end, end), text)
                return
        self._last_by_text[text] = len(self._cues)
        self._cues.append((start, end, text))
        self._size += len(text)

    def as_vtt(self) -> str:
        for cue in self._pieces.lines():
            self._add(*cue)
        cues = sorted(self._cues, key=lambda cue: cue[:2])
        return "WEBVTT\n" + "".join(f"\n{start} --> {end}\n{text}\n" for start, end, text in cues)


def _time(text: str) -> str:
    found = _TIME.fullmatch(text.strip())
    if not found:
        return "00:00:00.000"
    hours, minutes, seconds, fraction = found.groups(default="")
    return f"{int(hours):02}:{int(minutes):02}:{int(seconds):02}.{fraction:0<3}"


def _plain_text(text: str) -> str:
    text = _without_tags(text).replace(r"\h", " ").replace(r"\N", "\n").replace(r"\n", "\n")
    # An empty line would end the cue in WebVTT.
    lines = [line.strip() for line in text.split("\n") if line.strip()]
    return "\n".join(lines).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def _without_tags(text: str) -> str:
    """Removes the style tags and the drawings, which are coordinates ("m 0 0 l 100 0") and not text."""
    parts: list[str] = []
    drawing = False
    position = 0
    for tag in _TAGS.finditer(text):
        if not drawing:
            parts.append(text[position : tag.start()])
        if levels := _DRAWING.findall(tag[0]):
            drawing = int(levels[-1]) > 0
        position = tag.end()
    if not drawing:
        parts.append(text[position:])
    return "".join(parts)
