"""HTTP Range (RFC 9110, 14.2) egyetlen tartománnyal."""

import re
from dataclasses import dataclass

from stremhu.core.errors import AppError

_RANGE = re.compile(r"bytes\s*=\s*(\d{0,19})\s*-\s*(\d{0,19})", re.IGNORECASE | re.ASCII)


class RangeNotSatisfiable(AppError):
    def __init__(self, size: int) -> None:
        super().__init__("A kért tartomány nem szolgálható ki.")
        self.size = size


@dataclass(frozen=True, slots=True)
class ByteRange:
    start: int
    end: int  # az utolsó bájt, ez is beletartozik

    @property
    def length(self) -> int:
        return self.end - self.start + 1


def parse_range(header: str | None, size: int) -> ByteRange:
    """A kért tartomány a fájlon belülre vágva; fejléc nélkül a teljes fájl."""
    if header is None:
        return ByteRange(0, size - 1)
    found = _RANGE.fullmatch(header.strip())
    if not found or found.groups() == ("", ""):
        raise RangeNotSatisfiable(size)
    first, last = found.groups()
    if not first:  # „bytes=-500”: az utolsó 500 bájt
        requested = ByteRange(max(size - int(last), 0), size - 1)
    else:
        requested = ByteRange(int(first), min(int(last), size - 1) if last else size - 1)
    if requested.start >= size or requested.length <= 0:
        raise RangeNotSatisfiable(size)
    return requested
