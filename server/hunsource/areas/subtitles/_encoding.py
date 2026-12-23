"""Older Hungarian subtitles are not UTF-8; players would show wrong accents."""

import codecs

FIRST_CHOICE = "utf-8-sig"
_UTF_16 = (codecs.BOM_UTF16_LE, codecs.BOM_UTF16_BE)
MARK_BYTES = len(codecs.BOM_UTF16)  # how much of the beginning `second_choice` needs


def second_choice(beginning: bytes) -> str:
    """What it must be if it is not UTF-8."""
    return "utf-16" if beginning.startswith(_UTF_16) else "cp1250"
