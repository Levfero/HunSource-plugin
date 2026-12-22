"""Cinemeta, the catalogue of Stremio: titles and the seasons of a series by IMDb identifier."""

import re
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from typing import Any

from hunsource.areas.metadata._model import FIRST_YEAR
from hunsource.areas.metadata.catalogs.base import Catalog

# The name of the event, then the session: in brackets, or after a dash.
_EVENT_TITLE = re.compile(r"(.+?)(?:\s*\(| - ).")
_RACE = re.compile(r"(?<!sprint )\brace\)?\s*$", re.IGNORECASE)


@dataclass(frozen=True, slots=True)
class EpisodeInfo:
    aired: date | None = None
    title: str | None = None
    round_number: int | None = None

    @property
    def is_race(self) -> bool:
        """Whether it is the race itself, and not another session of the same weekend."""
        return self.round_number is not None and self.title is not None and _is_race(self.title)


@dataclass(frozen=True, slots=True)
class Description:
    title: str
    year: int | None
    animation: bool
    seasons: dict[int, int]  # number of episodes by season, without specials
    episodes: dict[tuple[int, int], EpisodeInfo] = field(default_factory=dict)


class Cinemeta(Catalog):
    async def describe(self, imdb_id: str, *, series: bool) -> Description | None:
        # A few titles are only listed under the other kind.
        for kind in ("series", "movie") if series else ("movie", "series"):
            answer = await self._get(f"https://v3-cinemeta.strem.io/meta/{kind}/{imdb_id}.json")
            meta = answer.get("meta") or {}
            if title := meta.get("name"):
                year = re.search(r"\d{4}", str(meta.get("releaseInfo") or meta.get("year") or ""))
                genres = {str(genre).lower() for genre in meta.get("genres") or []}
                videos = meta.get("videos") or []
                seasons = Counter(video["season"] for video in videos if (video.get("season") or 0) > 0)
                return Description(
                    title=str(title),
                    year=int(year[0]) if year else None,
                    animation=bool(genres & {"anime", "animation"}),
                    seasons=dict(sorted(seasons.items())),
                    episodes=_episode_details(videos),
                )
        return None


def _episode_details(videos: list[dict[str, Any]]) -> dict[tuple[int, int], EpisodeInfo]:
    """Air date, title and round number (for racing seasons) of every regular episode."""
    by_season: dict[int, list[tuple[int, date | None, str | None]]] = defaultdict(list)
    for video in videos:
        season, episode = video.get("season"), video.get("episode")
        if not isinstance(season, int) or not isinstance(episode, int) or season <= 0 or episode <= 0:
            continue
        aired = _parse_date(video.get("released"))
        name = str(video.get("name") or video.get("title") or "").strip() or None
        if aired or name:
            by_season[season].append((episode, aired, name))
    details: dict[tuple[int, int], EpisodeInfo] = {}
    for season, items in by_season.items():
        items.sort(key=lambda item: item[0])
        rounds = _race_rounds(items) if season >= FIRST_YEAR else {}
        for episode, aired, name in items:
            round_number = rounds.get(_event_name(name)) if name else None
            details[season, episode] = EpisodeInfo(aired=aired, title=name, round_number=round_number)
    return details


def _race_rounds(items: list[tuple[int, date | None, str | None]]) -> dict[str, int]:
    """Numbers the race weekends of a season in order (e.g. Australia -> 1, Abu Dhabi -> 23)."""
    rounds: dict[str, int] = {}
    for _, _, name in items:
        if name and _is_race(name):
            rounds.setdefault(_event_name(name), len(rounds) + 1)
    return rounds


def _is_race(title: str) -> bool:
    """The main event of a weekend, e.g. "Austria (Race)" or "THAILAND - Buriram - MotoGP Race"."""
    return bool(_event_name(title)) and _RACE.search(title) is not None


def _event_name(title: str) -> str:
    found = _EVENT_TITLE.match(title)
    return found[1].strip().lower() if found else ""


def _parse_date(raw: object) -> date | None:
    if not isinstance(raw, str) or len(raw) < 10:
        return None
    try:
        if len(raw) > 10:
            moment = datetime.fromisoformat(raw)
            # US evening/late-night shows are stored in UTC as early next morning (e.g. 07:00Z / 07:30Z).
            if moment.hour or moment.minute:
                return (moment - timedelta(hours=9)).date()
            return moment.date()
        return date.fromisoformat(raw)
    except ValueError:
        return None
