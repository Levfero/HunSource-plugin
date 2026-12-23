"""Sizes: the program counts in bytes, people read and set them in GiB."""

GIB = 1024**3
_TIB = 1024**4


def gibibytes(size: int, decimals: int = 1) -> str:
    """E.g. `1.5`, for a text that has the unit."""
    return f"{size / GIB:.{decimals}f}"


def shown(size: int) -> str:
    """E.g. `1.5 GiB` or `2.0 TiB`."""
    return f"{size / _TIB:.1f} TiB" if size >= _TIB else f"{gibibytes(size)} GiB"
