"""Fájl- és torrentnevek értelmezése: évad, epizód, minőség, nyelv."""

import re
from dataclasses import dataclass

from stremhu.areas.discovery._model import Episode, Quality

VIDEO_EXTENSIONS = (".mkv", ".mp4", ".avi", ".m4v", ".mov", ".ts", ".m2ts", ".webm", ".wmv", ".mpg", ".mpeg")

_SAMPLE = re.compile(r"(?:^|[ ._\[(-])(?:sample|trailer)(?:[ ._-]?\d{1,2})?[ \])]*\.\w+$", re.IGNORECASE)

# Sorrendben próbáljuk őket: a pontosabb jelölés nyer. Csoportok: évad, első epizód, utolsó epizód.
_EPISODE_PATTERNS = [
    re.compile(pattern, re.IGNORECASE)
    for pattern in (
        r"\bs(?P<season>\d{1,2})[ ._-]?e(?P<first>\d{1,4})(?:[ ._]?-?[ ._]?e(?P<last>\d{1,4}))?\b",
        r"\b(?P<season>\d{1,2})x(?P<first>\d{2,3})(?:-(?P<last>\d{2,3}))?\b",
        r"\b(?P<season>\d{1,2})\.?[ ._]*[ée]vad[ ._-]*(?P<first>\d{1,4})\.?[ ._]*r[ée]sz",
        r"\b(?:e|ep|episode)[ ._-]?(?P<first>\d{1,4})\b",
        r"\b(?P<first>\d{1,4})\.?[ ._]*r[ée]sz",
        # Animék szokásos jelölése: „Cím - 05 [1080p]”, „Cím - 05v2”
        r" - (?P<first>\d{1,4})(?:v\d)?(?=[ ._\[(]|$)",
        r"^(?P<first>\d{1,3})(?=[ ._-]|$)",
    )
]
_SEASON = re.compile(
    r"\bs(?P<a>\d{1,2})\b|\bseason[ ._-]?(?P<b>\d{1,2})\b|\b(?P<c>\d{1,2})\.?[ ._]*[ée]vad", re.IGNORECASE
)
_RESOLUTION = re.compile(r"\b(2160|1080|720|576|480)[pi]\b", re.IGNORECASE)
_UHD = re.compile(r"\b(?:4k|uhd)\b", re.IGNORECASE)
_HDR = re.compile(r"\b(?:hdr(?:10)?(?:\+|plus)?|dv|dovi|dolby[ ._]?vision)\b", re.IGNORECASE)
_HUNGARIAN = re.compile(r"\b(?:hun|hungarian|magyar)\b", re.IGNORECASE)
_SOURCES = {
    "Remux": re.compile(r"\bremux\b", re.IGNORECASE),
    "BluRay": re.compile(r"\b(?:blu-?ray|bdrip|brrip|bd)\b", re.IGNORECASE),
    "WEB-DL": re.compile(r"\bweb(?:-?dl)?\b", re.IGNORECASE),
    "WEBRip": re.compile(r"\bweb-?rip\b", re.IGNORECASE),
    "HDTV": re.compile(r"\bhdtv(?:rip)?\b", re.IGNORECASE),
    "DVD": re.compile(r"\bdvd(?:rip)?\b", re.IGNORECASE),
}


@dataclass(frozen=True, slots=True)
class Numbering:
    season: int | None = None
    episodes: range = range(0)

    def matches(self, wanted: Episode) -> bool:
        # Évad nélküli számozás (pl. egyévados anime) csak az 1. évadot jelentheti.
        return wanted.number in self.episodes and (self.season or 1) == wanted.season


def is_video(name: str) -> bool:
    return name.lower().endswith(VIDEO_EXTENSIONS) and not _SAMPLE.search(name)


def parse_numbering(name: str) -> Numbering:
    name = name.replace("_", " ")  # az aláhúzás a mintákban betűnek számítana
    season = _season(name)
    for pattern in _EPISODE_PATTERNS:
        if found := pattern.search(name):
            groups = found.groupdict()
            first, last = int(groups["first"]), int(groups.get("last") or groups["first"])
            if groups.get("season"):
                season = int(groups["season"])
            return Numbering(season, range(first, max(first, last) + 1))
    return Numbering(season)


def _season(name: str) -> int | None:
    found = _SEASON.search(name)
    return int(next(value for value in found.groups() if value)) if found else None


def parse_quality(*names: str, hungarian: bool = False) -> Quality:
    """Minőség a nevekből; az előbb megadott név a mérvadó, a későbbiek a hiányzókat pótolják."""
    names = tuple(name.replace("_", " ") for name in names)
    resolution = next((int(found[1]) for name in names if (found := _RESOLUTION.search(name))), None)
    if resolution is None and any(_UHD.search(name) for name in names):
        resolution = 2160
    return Quality(
        resolution=resolution,
        hdr=any(_HDR.search(name) for name in names),
        source=next(
            (label for name in names for label, pattern in _SOURCES.items() if pattern.search(name)), None
        ),
        hungarian=hungarian or any(_HUNGARIAN.search(name) for name in names),
    )
