from dataclasses import dataclass
from datetime import date
from typing import Literal

FIRST_YEAR = 1900  # a season with a number like this is a year


@dataclass(frozen=True, slots=True)
class MediaId:
    """An identifier as a player sends it."""

    catalog: Literal["imdb", "kitsu", "mal", "tmdb", "tvdb"]
    id: str  # with the `tt` prefix for IMDb, digits everywhere else
    season: int | None = None  # anime catalogues have no seasons
    episode: int | None = None  # none for a movie


@dataclass(frozen=True, slots=True)
class Episode:
    """One way to number an episode. Without a season it counts from the beginning of the series."""

    season: int | None
    number: int

    @property
    def is_by_year(self) -> bool:
        """Sports and daily shows: the season is a year, e.g. 2026."""
        return self.season is not None and self.season >= FIRST_YEAR


@dataclass(frozen=True, slots=True)
class Entry:
    """Anime catalogues list each season or story arc on its own, with numbers starting from 1."""

    titles: tuple[str, ...]
    number: int


@dataclass(frozen=True, slots=True)
class Media:
    """A movie, or an episode of a series."""

    imdb_ids: tuple[str, ...]  # some series have two entries; empty if it is not on IMDb
    titles: tuple[str, ...] = ()  # may be empty: the title is only looked up when it is needed
    # The same episode in every known numbering, the usual one first; empty for a movie.
    episodes: tuple[Episode, ...] = ()
    entry: Entry | None = None
    last_season: int | None = None
    year: int | None = None
    aired: date | None = None  # air date of the episode, for dated shows and sports
    episode_title: str | None = None  # e.g. "Abu Dhabi (Race)"
    round_number: int | None = None  # event round within a year-season, e.g. R23 for Formula 1

    @property
    def is_series(self) -> bool:
        return bool(self.episodes)
