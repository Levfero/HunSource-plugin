"""Searching by title: what to search for, and whether a torrent is really about that title."""

import re

from hunsource.areas.discovery._numbering import parse_numbering
from hunsource.areas.discovery._words import words
from hunsource.areas.metadata import Media

_ARTICLE = re.compile(r"^(?:a|az|the) (?=.)")
_SUBTITLE = re.compile(r"\s*[:\u2013\u2014]\s*|\s+-\s+")
_YEAR = re.compile(r"\b(?:19|20)\d{2}\b")
_LETTER_DIGIT = re.compile(r"([a-z])(\d)")
# A year in them belongs to what is before it.
_BRACKET = re.compile(r"[()\[\]{}/|](?!(?:19|20)\d{2}\b)")
_DASH = re.compile(r"[\s._]-[\s._]")
# What may follow a title in a name, besides anything with a number, e.g. "s01" or "2024".
_AFTER_TITLE = re.compile(
    r"us|uk|au|nz|ca|hun|hungarian|magyar|eng|english|multi|dual"
    r"|season|seasons|series|miniseries|mini|evad|sorozat|minisorozat|special|specials|ova"
    r"|complete|completed|full|final|teljes|komplett|osszes|collection|pack|batch"
    r"|dubbed|subbed|hundub|hunsub|uncensored|internal"
    r"|bluray|bd|bdrip|brrip|dvd|dvdrip|web|webrip|hdtv|tvrip|remux|uncut|extended|remastered|repack|proper"
    r"|blu|vhsrip|satrip|hdrip|cam|ts|uhd|hd|sd|hdr|dv|imax|hevc|avc|xvid|divx|dts|nf|amzn|dsnp|hmax|mkv|avi|mp4"
    r"|hunsubbed|szinkronizalt|feliratos|directors|rendezoi|bovitett|vagatlan|felujitott|unrated|theatrical"
    r"|custom|limited|retail|read|ext|collectors"
)
# "Shrek 2" is not "Shrek". But "Shrek 1" is, so that number is left out.
_ANOTHER_PART = re.compile(r"[2-9]|[1-9]\d")
# These may follow it too if the year is right, e.g. "Dune Part One 2021" and "Watchmen Ultimate Cut 2009".
_AFTER_DATED = ("part", "chapter", "dc", "noir", "redux", "restored", "ultimate")
_LONG_TITLE_WORDS = 3  # such a title is hardly ever a part of another one
_SHORT_WORD = 3  # letters: e.g. "It", "Up" and "Us" may be anywhere in another title


def plain(text: str) -> str:
    """The words of a title. An apostrophe does not split one, because names often leave it out."""
    return words(re.sub(r"['\u2019`]", "", text))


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
                # A long series may have more torrents than what a search returns, one for each episode.
                found += [f"{short} {e.number:02}" for e in media.episodes if e.season is None]
                found.append(f"{short} s{season:02}")
        found += [plain(title), short]
    return [query for query in dict.fromkeys(found) if len(query) > 1]


def is_about(torrent_name: str, media: Media) -> bool:
    """Whether the name is that of one of the titles, not of something else with the same words in it."""
    raw = plain(torrent_name)
    names = (f" {raw} ", f" {_LETTER_DIGIT.sub(r'\1 \2', raw)} ")
    # In brackets there is often the title in another language.
    pieces = _BRACKET.sub(" 0 ", torrent_name)
    if media.is_series:
        # Of sports the name of the event may also stand between the title and the numbers.
        may_continue = any(episode.is_by_year for episode in media.episodes)
        wanted = {part for title in media.titles for part in (plain(title), _main_part(title)) if part}
        return any(
            f" {title} " in name if may_continue else _names_series(name, title, media)
            for title in wanted
            for name in (*names, f" {plain(pieces)} ")
        )
    titles = {_ARTICLE.sub("", plain(title)) for title in media.titles} - {""}
    # An episode may have the title of a movie, but "Open Season 2" is one.
    in_titles = {season for title in titles for season in parse_numbering(title).seasons}
    if any(season > 0 and season not in in_titles for season in parse_numbering(raw).seasons):
        return False
    years = [int(year) for year in _YEAR.findall(raw) if f" {year} " not in f" {' '.join(titles)} "]
    # Catalogues and release names often differ by one year.
    if media.year and years and all(abs(year - media.year) > 1 for year in years):
        return False
    is_dated = media.year in years
    if is_dated:
        # Without the subtitle only the exact year tells the parts of a series apart.
        main_parts = {_main_part(title) for title in media.titles if _SUBTITLE.search(title)} - {""}
        if any(
            " " in part or _ends_title(word)
            for part in main_parts
            for name in names
            for word in _following(name, part)
        ):
            return True
    pieces = _DASH.sub(" 0 ", pieces)
    return any(
        _names_movie(f" 0{name}", title, is_dated=is_dated)
        for title in titles
        for name in (*names, f" {plain(pieces)} ")
    )


def _names_series(name: str, title: str, media: Media) -> bool:
    """Whether the title stands in the name as a whole: "Dexter: Original Sin" is not "Dexter"."""
    # An older year right after the title: the original, which the wanted one is a remake of.
    oldest = media.year - 1 if media.year and media.entry is None else 0
    return any(
        _ends_title(word) and not (_YEAR.fullmatch(word) and int(word) < oldest)
        for word in _following(name, title)
    )


def _names_movie(name: str, title: str, *, is_dated: bool) -> bool:
    """A short title has to stand in the name as a whole: "It Follows" is not "It"."""
    length = len(title.split())
    # Before a single word anything would make another title; two may follow e.g. the name of the actor.
    # With the right year so may a longer word: "James Bond Skyfall 2012".
    is_first = length == 1 and (not is_dated or len(title) <= _SHORT_WORD)
    following = _following(name, title, before=r"(?<= 0 )(?:(?:the|az?) )?" if is_first else "(?<= )")
    return any(
        (length >= _LONG_TITLE_WORDS or _ends_title(word) or (is_dated and word in _AFTER_DATED))
        and not _ANOTHER_PART.fullmatch(word)
        for word in following
    )


def _following(name: str, title: str, before: str = "(?<= )") -> list[str]:
    """The word after the title, or nothing at the end, for each place where the title is."""
    return re.findall(rf"{before}{re.escape(title)} (?:(?:the|az?) )?(\S*)", name)


def _ends_title(word: str) -> bool:
    return not word or bool(re.search(r"\d", word) or _AFTER_TITLE.fullmatch(word))


def _main_part(title: str) -> str:
    """The title without its subtitle and article."""
    return _ARTICLE.sub("", plain(_SUBTITLE.split(title)[0]))
