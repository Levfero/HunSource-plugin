"""Reads the actual audio and subtitle languages from a torrent's technical details.

The text is what uploaders paste: the output of MediaInfo in English or Hungarian, or a few lines such as
"Hangsáv: Japán 2.0 FLAC".
"""

import html
import re
from dataclasses import dataclass

LANGUAGES = {
    "hun": re.compile(r"\b(?:hun|hu|hungarian|magyar)\b", re.IGNORECASE),
    "eng": re.compile(r"\b(?:eng|en|english|angol)\b", re.IGNORECASE),
    "jpn": re.compile(r"\b(?:jpn|jap|ja|japanese|japán|japan)\b", re.IGNORECASE),
    "kor": re.compile(r"\b(?:kor|korean|koreai)\b", re.IGNORECASE),
    "ger": re.compile(r"\b(?:ger|deu|german|német)\b", re.IGNORECASE),
    "fre": re.compile(r"\b(?:fre|fra|french|francia)\b", re.IGNORECASE),
    "spa": re.compile(r"\b(?:spa|spanish|spanyol)\b", re.IGNORECASE),
    "ita": re.compile(r"\b(?:ita|italian|olasz)\b", re.IGNORECASE),
}

_LINE_END = re.compile(r"<\s*(?:br|/p|/div|/li|/tr)\b[^>]*>", re.IGNORECASE)
_TAG = re.compile(r"<[^>]+>")

# The headings of MediaInfo: "Audio #1", "Hang #2", "Szöveg", "Video".
_HEADING = re.compile(
    r"(?:(?P<audio>audio|hang)|(?P<subtitle>text|szöveg)"
    r"|general|általános|video|videó|menu|menü|chapters)(?: *#? *\d+)?",
    re.IGNORECASE,
)
_LANGUAGE = re.compile(r"(?:language|nyelv|title|cím)[ .]*:(.*)", re.IGNORECASE)
# A single line that lists everything.
_LIST = re.compile(
    r"(?:(?P<audio>hang(?:sáv)?(?:ok)?|audio|szinkron)|(?P<subtitle>felirat(?:ok)?|subtitles?|subs?))"
    r"[ .]*[:=](?P<values>.*)",
    re.IGNORECASE,
)


@dataclass(frozen=True, slots=True)
class Tracks:
    """Languages by their three-letter codes; empty if the details do not tell."""

    audio: tuple[str, ...] = ()
    subtitles: tuple[str, ...] = ()


def parse_tracks(details: str) -> Tracks:
    found: dict[str, set[str]] = {"audio": set(), "subtitle": set()}
    section: str | None = None
    for line in _lines(details):
        if heading := _HEADING.fullmatch(line):
            section = heading.lastgroup
        elif listed := _LIST.fullmatch(line):
            found["audio" if listed["audio"] else "subtitle"].update(_languages(listed["values"]))
        elif section and (language := _LANGUAGE.fullmatch(line)):
            found[section].update(_languages(language[1]))
    return Tracks(_in_order(found["audio"]), _in_order(found["subtitle"]))


def _lines(details: str) -> list[str]:
    text = html.unescape(_TAG.sub(" ", _LINE_END.sub("\n", details)))
    return [" ".join(line.split()) for line in text.splitlines() if line.strip()]


def _languages(text: str) -> set[str]:
    return {code for code, pattern in LANGUAGES.items() if pattern.search(text)}


def _in_order(codes: set[str]) -> tuple[str, ...]:
    return tuple(code for code in LANGUAGES if code in codes)
