"""Reads file and torrent names: type, quality, language."""

import re

from hunsource.areas.discovery._model import Quality

VIDEO_EXTENSIONS = (".mkv", ".mp4", ".avi", ".m4v", ".mov", ".ts", ".m2ts", ".webm", ".wmv", ".mpg", ".mpeg")

_RESOLUTION = re.compile(r"\b(2160|1080|720|576|480)[pi]\b", re.IGNORECASE)
_SIZE = re.compile(r"\b(\d{3,4}) ?x ?\d{3,4}\b", re.IGNORECASE)
# By the width of the picture, because the height is often cropped.
_BY_WIDTH = [(3800, 2160), (1900, 1080), (1200, 720), (0, 480)]
_UHD = re.compile(r"\b(?:4k|uhd)\b", re.IGNORECASE)
_HDR = re.compile(r"\b(?:hdr(?:10)?(?:\+|plus)?|dv|dovi|dolby[ ._]?vision)\b", re.IGNORECASE)
# Two-letter codes are left out: they may be words of the title.
_AUDIO = {
    "hun": re.compile(r"\b(?:hun|hungarian|magyar)\b", re.IGNORECASE),
    "eng": re.compile(r"\b(?:eng|english|angol)\b", re.IGNORECASE),
    "jpn": re.compile(r"\b(?:jpn|jap|japanese|japán)\b", re.IGNORECASE),
}
# "HunSub", "Eng.Sub", "magyar felirattal": a language that is not that of the sound.
_SUBTITLES = re.compile(
    r"\b(?:(?P<hun>hun(?:garian)?|magyar)|eng(?:lish)?|angol|jpn|jap)[ .-]?"
    r"(?:sub(?:s|bed|titles?|titled)?|felirat(?:os|tal|ok)?)\b",
    re.IGNORECASE,
)
_SOURCES = {
    "CAM": re.compile(r"\b(?:(?:hd)?cam(?:-?rip)?|hd-?ts|telesync)\b", re.IGNORECASE),
    "Remux": re.compile(r"\b(?:bd)?remux\b", re.IGNORECASE),
    "BluRay": re.compile(r"\b(?:blu-?ray|bdrip|brrip|bd)\b", re.IGNORECASE),
    "WEB-DL": re.compile(r"\bweb(?:-?dl)?\b(?![-. ]rip\b)", re.IGNORECASE),
    "WEBRip": re.compile(r"\bweb[-. ]?rip\b", re.IGNORECASE),
    "HDTV": re.compile(r"\bhdtv(?:rip)?\b", re.IGNORECASE),
    "DVD": re.compile(r"\bdvd(?:rip)?\b", re.IGNORECASE),
}

# What stands before these may be the title, and there is a film called "Cam" and another called "Madame Web".
_AFTER_THE_TITLE = re.compile(r"\b(?:(?:19|20)\d\d|s\d{1,2}(?:[ .]?e\d+)?)\b.*", re.IGNORECASE)

_CODECS = {
    "AV1": re.compile(r"\bav1\b", re.IGNORECASE),
    "x265": re.compile(r"\b(?:x265|h[. ]?265|hevc)\b", re.IGNORECASE),
    "x264": re.compile(r"\b(?:x264|h[. ]?264|avc)\b", re.IGNORECASE),
}
# The better ones come first, because names often give several.
_SOUNDS = {
    "Atmos": re.compile(r"\batmos\b", re.IGNORECASE),
    "DTS:X": re.compile(r"\bdts[-:. ]?x\b", re.IGNORECASE),
    "TrueHD": re.compile(r"\btrue-?hd", re.IGNORECASE),
    "DTS-HD": re.compile(r"\bdts[-. ]?hd", re.IGNORECASE),
    "FLAC": re.compile(r"\bflac", re.IGNORECASE),
    "DTS": re.compile(r"\bdts\b", re.IGNORECASE),
    "DD+": re.compile(r"\b(?:ddp|dd\+|e-?ac-?3)", re.IGNORECASE),
    "DD": re.compile(r"\b(?:dd|ac-?3)(?=\d|\b)", re.IGNORECASE),
    "AAC": re.compile(r"\baac", re.IGNORECASE),
}
_CHANNELS = re.compile(r"(?<!\d)(?<!\d\.)([257]\.[01])(?!\.?\d)")
# "3D" may be a word of the title, so it only counts after the year or together with the way it is stored.
# SBS alone is a television channel.
_3D = re.compile(
    r"\b(?:h|half|full)[ .-]?sbs\b|\b(?:19|20)\d\d\b.*\b3d\b"
    r"|\b3d[ .-]*(?:h|half|f|full)?[ .-]*(?:sbs|ou|tab)\b|\b(?:h|half|full)[ .-]?ou[ .-]*3d\b",
    re.IGNORECASE,
)
_DOLBY_VISION = re.compile(r"\b(?:dv|dovi|dolby[ ._]?vision)\b", re.IGNORECASE)


def is_video(name: str) -> bool:
    return name.lower().endswith(VIDEO_EXTENSIONS)


def names_hungarian_subtitles(*names: str) -> bool:
    return any(found["hun"] for name in names for found in _SUBTITLES.finditer(name.replace("_", " ")))


def parse_quality(*names: str, hungarian: bool = False, resolution: int | None = None) -> Quality:
    """Quality from the names; earlier names come first, and the given values fill in what is missing."""
    names = tuple(name.replace("_", " ") for name in names)
    named = next((int(found[1]) for name in names if (found := _RESOLUTION.search(name))), None)
    if named is None and any(_UHD.search(name) for name in names):
        named = 2160
    if named is None and (size := next((s for name in names if (s := _SIZE.search(name))), None)):
        named = next(height for width, height in _BY_WIDTH if int(size[1]) >= width)
    of_sound = [_SUBTITLES.sub(" ", name) for name in names]
    return Quality(
        resolution=named or resolution,
        hdr=any(_HDR.search(name) for name in names),
        dolby_vision=any(_DOLBY_VISION.search(name) for name in names),
        is_3d=any(_3D.search(name) for name in names),
        source=_first(_SOURCES, tuple(part for name in names for part in (_without_title(name), name))),
        codec=_first(_CODECS, names),
        sound=_first(_SOUNDS, names),
        channels=next((found[1] for name in names if (found := _CHANNELS.search(name))), None),
        audio=tuple(
            code
            for code, pattern in _AUDIO.items()
            if (code == "hun" and hungarian) or any(pattern.search(name) for name in of_sound)
        ),
    )


def _without_title(name: str) -> str:
    found = _AFTER_THE_TITLE.search(name)
    return found[0] if found else ""


def _first(patterns: dict[str, re.Pattern[str]], names: tuple[str, ...]) -> str | None:
    """The first label that fits a name; earlier names come first."""
    return next(
        (label for name in names for label, pattern in patterns.items() if pattern.search(name)), None
    )
