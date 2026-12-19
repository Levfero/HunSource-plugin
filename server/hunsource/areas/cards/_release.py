"""Reads what only the cards show from the names: title, year, release group and the like."""

import re
from dataclasses import dataclass

_EXTENSION = re.compile(r"\.[A-Za-z][A-Za-z0-9]{1,4}$")
_TEAM_IN_FRONT = re.compile(r"^\s*\[([^\]]+)\]\s*")
_GROUP_AT_THE_END = re.compile(r"-\s?([A-Za-z0-9]{2,20})$")
# An episode, or the second half of a word like WEB-DL.
_NOT_A_GROUP = re.compile(r"e?\d+|dl|rip|hd|ray|ma|hra|x", re.IGNORECASE)
_YEAR = re.compile(r"(?<=[ (\[])(?:19|20)\d{2}(?=$|[ )\]])")
# The title ends where any of these starts.
_AFTER_THE_TITLE = re.compile(
    r"\b(?:s\d{1,2}(?: ?e\d+)?|e\d{2,4}|\d{1,2}x\d{2,3}|\d+\.? ?évad|season \d+|complete"
    r"|(?:2160|1080|720|576|480)[pi]|4k|uhd|bdrip|brrip|blu-?ray|remux|web(?:-?dl|-?rip)?|hdtv|dvd(?:rip)?"
    r"|hun|eng|x26[45]|h ?26[45]|hevc|avc|av1|proper|repack|extended|remastered|unrated)\b"
    r"|[\[(]| - \d",
    re.IGNORECASE,
)
# Their short names only count right before WEB, because most of them may be words of a title.
_NETWORKS = {
    **{"AMZN": "Amazon", "ATVP": "Apple TV+", "CR": "Crunchyroll", "DSNP": "Disney+", "HMAX": "HBO Max"},
    **{"HULU": "Hulu", "MAX": "HBO Max", "NF": "Netflix", "PCOK": "Peacock", "PMTP": "Paramount+"},
    **{"SKST": "SkyShowtime"},
}
_NETWORK = re.compile(rf"\b({'|'.join(_NETWORKS)})(?= web)", re.IGNORECASE)
_EDITIONS = {
    "Extended": re.compile(r"\bextended\b", re.IGNORECASE),
    "Director's Cut": re.compile(r"\bdirector'?s cut\b", re.IGNORECASE),
    "Theatrical": re.compile(r"\btheatrical\b", re.IGNORECASE),
    "Remastered": re.compile(r"\bremaster(?:ed)?\b", re.IGNORECASE),
    "Unrated": re.compile(r"\bunrated\b", re.IGNORECASE),
    "IMAX": re.compile(r"\bimax\b", re.IGNORECASE),
}


@dataclass(frozen=True, slots=True)
class Release:
    title: str | None
    year: str | None
    group: str | None
    network: str | None
    editions: tuple[str, ...]


def read_release(file_name: str, torrent_name: str) -> Release:
    """The file's name comes first; the torrent's name fills in what is missing from it."""
    file, torrent = _read(file_name), _read(torrent_name)
    # Release groups often abbreviate the name of the file, e.g. `group-tmov.2024.720p.mkv`.
    is_short = file.title is not None and file.title.islower() and " " not in file.title
    return Release(
        title=(torrent.title if is_short else None) or file.title or torrent.title,
        year=file.year or torrent.year,
        group=file.group or torrent.group,
        network=file.network or torrent.network,
        editions=file.editions or torrent.editions,
    )


def _read(name: str) -> Release:
    text = _EXTENSION.sub("", name)
    team = _TEAM_IN_FRONT.match(text)
    text = text[team.end() :] if team else text
    group = _GROUP_AT_THE_END.search(text)
    if group and _NOT_A_GROUP.fullmatch(group[1]):
        group = None
    text = re.sub(r"[._]+", " ", text)
    end = _AFTER_THE_TITLE.search(text)
    # A year at the beginning is the title itself, and of several ones the last is the year.
    years = list(_YEAR.finditer(text, 1))
    title = text[
        : min([found.start() for found in (end, years[-1] if years else None) if found] or [len(text)])
    ]
    network = _NETWORK.search(text)
    return Release(
        title=title.strip(" -([") or None,
        year=years[-1][0] if years else None,
        group=group[1] if group else team[1] if team else None,
        network=_NETWORKS[network[1].upper()] if network else None,
        editions=tuple(label for label, pattern in _EDITIONS.items() if pattern.search(text)),
    )
