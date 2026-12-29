"""Searching by title: what to search for, and whether a torrent is really about that title."""

import re

from hunsource.areas.discovery._numbering import parse_numbering
from hunsource.areas.discovery._words import words
from hunsource.areas.metadata import Media

_ARTICLE = re.compile(r"^(?:a|az|the) (?=.)")
_SUBTITLE = re.compile(r"\s*[:\u2013\u2014]\s*|\s+-\s+")
_YEAR = re.compile(r"\b(?:19|20)\d{2}\b")
_LETTER_DIGIT = re.compile(r"([a-z])(\d)")
_BRACKET = re.compile(r"[(\[/|]")
# What may follow the title of a series in a name, besides anything with a number, e.g. "s01" or "2024".
_AFTER_TITLE = re.compile(
    r"us|uk|au|nz|ca|hun|hungarian|magyar|eng|english|multi|dual"
    r"|season|seasons|series|miniseries|mini|evad|sorozat|minisorozat|special|specials|ova"
    r"|complete|completed|full|final|teljes|komplett|osszes|collection|pack|batch"
    r"|dubbed|subbed|hundub|hunsub|uncensored|internal"
    r"|bluray|bd|bdrip|brrip|dvd|dvdrip|web|webrip|hdtv|tvrip|remux|uncut|extended|remastered|repack|proper"
)

# The same for a movie. A number, e.g. "1080p" or "x264", ends the title as well.
_AFTER_MOVIE = re.compile(
    _AFTER_TITLE.pattern
    + r"|part|resz|xvid|divx|hevc|avc|uhd|hdr|dv|hd|sd|imax|tvrip|satrip|vhsrip|hdrip|cam|ts"
    r"|hunsubbed|szinkronizalt|feliratos|directors|rendezoi|bovitett|vagatlan|felujitott|unrated|theatrical"
    r"|custom|limited|retail|read|ext|collectors|mkv|avi|mp4"
)
# Where a name has more than one title, or something else before the title.
_PIECE = re.compile(r"[()\[\]{}/|]|[\s._]-[\s._]")
_LONG_TITLE_WORDS = 3  # such a title is hardly ever a part of another one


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
    in_titles = {word for title in media.titles for word in plain(title).split()}
    years = [int(year) for year in _YEAR.findall(raw) if year not in in_titles]
    if media.is_series:
        # A remake is not the original. Later years may be those of a season.
        if media.year and media.entry is None and years and max(years) < media.year - 1:
            return False
        # Of sports the name of the event may also stand between the title and the numbers.
        may_continue = any(episode.is_by_year for episode in media.episodes)
        # In brackets there is often the title in another language.
        ended = f" {plain(_BRACKET.sub(' 0 ', torrent_name))} "
        wanted = {part for title in media.titles for part in (plain(title), _main_part(title)) if part}
        return any(
            f" {title} " in name if may_continue else _names_series(name, title)
            for title in wanted
            for name in (*names, ended)
        )
    if any(season > 0 for season in parse_numbering(raw).seasons):
        return False  # an episode may have the title of a movie
    # Catalogues and release names often differ by one year.
    if media.year and years and all(abs(year - media.year) > 1 for year in years):
        return False
    if not years:
        return any(_names_movie(torrent_name, title) for title in media.titles)
    # Without the subtitle only the exact year tells the parts of a series apart.
    return any(
        f" {_ARTICLE.sub('', plain(title))} " in name
        or (media.year in years and f" {_main_part(title)} " in name)
        for title in media.titles
        if plain(title)
        for name in names
    )


def _names_series(name: str, title: str) -> bool:
    """Whether the title stands in the name as a whole: "Dexter: Original Sin" is not "Dexter"."""
    following = re.findall(rf"(?<= ){re.escape(title)} (?:(?:the|az?) )?(\S*)", name)
    return any(not word or re.search(r"\d", word) or _AFTER_TITLE.fullmatch(word) for word in following)


def _names_movie(torrent_name: str, title: str) -> bool:
    """For a name without a year. A short title has to stand there as a whole: "It Follows" is not "It"."""
    wanted = _ARTICLE.sub("", plain(title))
    length = len(wanted.split())
    if length >= _LONG_TITLE_WORDS:
        return f" {wanted} " in f" {plain(torrent_name)} "
    # Before a single word anything would make another title; two may follow e.g. the name of the actor.
    before = "^" if length == 1 else r"(?:^|(?<= ))"
    pieces = [_ARTICLE.sub("", plain(piece)) for piece in _PIECE.split(torrent_name)]
    following = [
        word for piece in pieces for word in re.findall(rf"{before}{re.escape(wanted)}(?: (\S+)|$)", piece)
    ]
    return bool(wanted) and any(
        not word or re.search(r"\d", word) or _AFTER_MOVIE.fullmatch(word) for word in following
    )


def _main_part(title: str) -> str:
    """The title without its subtitle and article."""
    return _ARTICLE.sub("", plain(_SUBTITLE.split(title)[0]))
