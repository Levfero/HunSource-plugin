"""Searching by title: what to search for, and whether a torrent is really about that title."""

import re
import unicodedata

from hunsource.areas.metadata import Media

_ARTICLE = re.compile(r"^(?:a|az|the) (?=.)")
_SUBTITLE = re.compile(r"\s*[:\u2013\u2014]\s*|\s+-\s+")
_YEAR = re.compile(r"\b(?:19|20)\d{2}\b")
_LETTER_DIGIT = re.compile(r"([a-z])(\d)")


def plain(text: str) -> str:
    """Lower case words without accents and punctuation, separated by single spaces."""
    letters = unicodedata.normalize("NFD", re.sub(r"['\u2019`]", "", text.lower()))
    kept = "".join(letter for letter in letters if not unicodedata.combining(letter))
    return " ".join(re.findall(r"[^\W_]+", kept))


def queries(media: Media) -> list[str]:
    """What to search for, the most promising first."""
    found: list[str] = []
    for title in media.titles:
        short = _main_part(title)
        if media.episodes and (season := media.episodes[0].season):
            if media.episodes[0].is_by_year:
                if media.aired:
                    found.append(f"{short} {media.aired:%Y %m %d}")
                if media.round_number:
                    found.append(f"{short} {season} r{media.round_number:02}")
                found.append(f"{short} {season}")
            else:
                found.append(f"{short} s{season:02}")
        found += [plain(title), short]
    return [query for query in dict.fromkeys(found) if len(query) > 1]


def is_about(torrent_name: str, media: Media) -> bool:
    """Whether the name contains one of the titles, and not another movie of the same series."""
    raw = plain(torrent_name)
    names = (f" {raw} ", f" {_LETTER_DIGIT.sub(r'\1 \2', raw)} ")
    if media.is_series:
        return any(
            f" {_main_part(title)} " in name for title in media.titles if _main_part(title) for name in names
        )
    years = [int(year) for year in _YEAR.findall(names[0])]
    # Catalogues and release names often differ by one year.
    if media.year and years and all(abs(year - media.year) > 1 for year in years):
        return False
    # Without the subtitle only the exact year tells the parts of a series apart.
    return any(
        f" {_ARTICLE.sub('', plain(title))} " in name
        or (media.year in years and f" {_main_part(title)} " in name)
        for title in media.titles
        if plain(title)
        for name in names
    )


def _main_part(title: str) -> str:
    """The title without its subtitle and article."""
    return _ARTICLE.sub("", plain(_SUBTITLE.split(title)[0]))
