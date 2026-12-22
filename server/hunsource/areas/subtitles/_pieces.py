"""Puts the lines of songs together again.

Karaoke effects are generated: every word, syllable or letter becomes an event of its own, with its place on
the screen, often for every frame. Without the styling these would cover the screen, so their places tell what
belongs together.
"""

import re
from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from functools import lru_cache
from itertools import pairwise
from statistics import median

_POSITION = re.compile(r"\\pos\(\s*([-\d.]+)\s*,\s*([-\d.]+)")
_MOVE = re.compile(r"\\move\(\s*([-\d.]+)\s*,\s*([-\d.]+)\s*,\s*([-\d.]+)\s*,\s*([-\d.]+)")
_NARROW = frozenset("iíjlftrI.,:;!'|()-")
_WIDE = frozenset("mwMW")
# How much farther a letter has to be from the previous one than expected, measured in letters.
_SPACE = 0.3
# The ones in a line may be this much higher or lower, and shaking ones move this much between two frames.
_NEAR = 6
_FRAME_SECONDS = 0.2
_FADES_SECONDS = 1
# So many of the same text are looked at to find the one that continues.
_RECENT = 50

type Place = tuple[float, float]
type _Line = tuple[str, str, str]  # start, end, text


@dataclass(frozen=True, slots=True)
class Piece:
    style: str
    text: str
    comes_from: Place
    place: Place


@dataclass(slots=True)
class _Shown:
    start: str  # "00:01:23.450", so they can be compared
    end: str
    text: str
    place: Place  # the latest one


def find_piece(style: str, text: str, tagged: str, *, is_effect: bool) -> Piece | None:
    """`None` if it is a whole line, or if nothing tells where it is on the screen."""
    if not is_effect and len(text.split()) > 1:
        return None
    if found := _MOVE.search(tagged):
        x, y, to_x, to_y = map(float, found.groups())
        return Piece(style, text, (x, y), (to_x, to_y))
    if found := _POSITION.search(tagged):
        x, y = map(float, found.groups())
        return Piece(style, text, (x, y), (x, y))
    return None


class Pieces:
    def __init__(self) -> None:
        self._styles: dict[str, dict[str, list[_Shown]]] = {}  # by style and text
        self._whole: dict[str, list[_Line]] = {}
        self.size = 0

    def add(self, piece: Piece, start: str, end: str) -> None:
        """Extends the earlier one at the same place if they touch: layers, frames, and flying in or out."""
        same_text = self._styles.setdefault(piece.style, {}).setdefault(piece.text, [])
        is_frame = piece.comes_from == piece.place and _seconds(end) - _seconds(start) < _FRAME_SECONDS
        touching = [s for s in same_text[-_RECENT:] if s.start <= start <= s.end]
        earlier = next((s for s in touching if s.place in (piece.comes_from, piece.place)), None)
        if earlier is None and is_frame:
            earlier = next((s for s in touching if _are_near(s.place, piece.place)), None)
        if earlier:
            earlier.end = max(earlier.end, end)
            if is_frame:
                earlier.place = piece.place
            return
        same_text.append(_Shown(start, end, piece.text, piece.place))
        self.size += len(piece.text)

    def lines(self) -> Iterator[tuple[str, str, str]]:
        """Start, end and text of each line, in the order of their start."""
        found: list[_Line] = []
        for style, texts in self._styles.items():
            kept = list(self._whole.get(style, []))
            lines = _lines(shown for same_text in texts.values() for shown in same_text)
            # The longest first, so whatever repeats a part of one comes after it.
            for line in sorted(lines, key=_distinct_letters, reverse=True):
                if not _is_echo(line, kept):
                    whole = (min(s.start for s in line), max(s.end for s in line), _joined(line))
                    kept.append(whole)
                    found.append(whole)
        yield from sorted(found)

    def add_whole(self, style: str, text: str, start: str, end: str) -> None:
        """A line that is not in pieces, but there may be pieces that repeat it."""
        self._whole.setdefault(style, []).append((start, end, text))


def _distinct_letters(line: list[_Shown]) -> int:
    return sum(map(len, {shown.text for shown in line}))


def _is_echo(line: list[_Shown], others: list[_Line]) -> bool:
    """Whether it only repeats parts of a longer line that is there at the same time: a trail of light."""
    texts = {shown.text for shown in line}
    middle = (_seconds(min(s.start for s in line)) + _seconds(max(s.end for s in line))) / 2
    return any(
        _seconds(start) <= middle <= _seconds(end) + _FADES_SECONDS
        and len(text) > sum(map(len, texts))
        and all(piece in text for piece in texts)
        for start, end, text in others
    )


def _are_near(one: Place, other: Place) -> bool:
    return abs(one[0] - other[0]) <= _NEAR and abs(one[1] - other[1]) <= _NEAR


def _lines(pieces: Iterable[_Shown]) -> Iterator[list[_Shown]]:
    """What is at the same height at the same time.

    The next line may already be coming in while the previous one is going out.
    """
    open_lines: list[list[_Shown]] = []
    for shown in sorted(pieces, key=lambda shown: (shown.start, shown.place)):
        middle = (_seconds(shown.start) + _seconds(shown.end)) / 2
        still_open: list[list[_Shown]] = []
        for line in open_lines:
            if _seconds(max(s.end for s in line)) < _seconds(shown.start):
                yield line
            else:
                still_open.append(line)
        open_lines = still_open
        for line in open_lines:
            if abs(line[0].place[1] - shown.place[1]) <= _NEAR and middle <= _seconds(
                min(s.end for s in line)
            ):
                line.append(shown)
                break
        else:
            open_lines.append([shown])
    yield from open_lines


def _joined(pieces: list[_Shown]) -> str:
    """Words and syllables are separated by spaces. Between letters it depends on how far they are."""
    pieces = sorted(pieces, key=lambda piece: piece.place)
    pairs = list(pairwise(pieces))
    ratios = [_gap(*pair) / _expected(*pair) for pair in pairs if _are_letters(*pair)]
    letter = median(ratios) if len(ratios) > 1 else 0
    text = pieces[0].text
    for before, after in pairs:
        is_same_word = (
            _are_letters(before, after)
            and _gap(before, after) <= (_expected(before, after) + _SPACE) * letter
        )
        text += after.text if is_same_word else f" {after.text}"
    return text


def _are_letters(before: _Shown, after: _Shown) -> bool:
    return len(before.text) == len(after.text) == 1


def _gap(before: _Shown, after: _Shown) -> float:
    return after.place[0] - before.place[0]


def _expected(before: _Shown, after: _Shown) -> float:
    """Between the middles of two letters next to each other, measured in letters."""
    return (_width(before.text) + _width(after.text)) / 2


def _width(letter: str) -> float:
    return 0.5 if letter in _NARROW else 1.5 if letter in _WIDE else 1.0


@lru_cache(maxsize=4096)
def _seconds(time: str) -> float:
    hours, minutes, seconds = time.split(":")
    return int(hours) * 3600 + int(minutes) * 60 + float(seconds)
