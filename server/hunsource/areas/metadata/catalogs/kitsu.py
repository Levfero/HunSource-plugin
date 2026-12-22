"""Kitsu, an anime catalogue, and the Stremio add-on that links its episodes to IMDb."""

from dataclasses import dataclass
from typing import Any

from hunsource.areas.metadata._model import Episode
from hunsource.areas.metadata.catalogs.base import Catalog, imdb_id_or_none

_ADDON = "https://anime-kitsu.strem.fun/meta/series"
_API = "https://kitsu.io/api/edge"


@dataclass(frozen=True, slots=True)
class Anime:
    imdb_id: str | None
    titles: tuple[str, ...]
    episodes: tuple[Episode, ...] = ()


class Kitsu(Catalog):
    async def find(self, kitsu_id: str, episode: int | None) -> Anime | None:
        """The anime linked to IMDb, with every number of the episode."""
        meta = (await self._get(f"{_ADDON}/kitsu:{kitsu_id}.json")).get("meta") or {}
        if not meta.get("name"):
            return None
        numbers: tuple[Episode, ...] = ()
        if episode is not None:
            videos = meta.get("videos") or []
            video = next((video for video in videos if _is_episode(video, episode)), {})
            numbers = _numbers(video, episode)
        return Anime(imdb_id_or_none(meta.get("imdb_id")), (str(meta["name"]),), numbers)

    async def absolute_numbers(self, imdb_id: str) -> dict[Episode, int]:
        """The number of every episode counted from the beginning of the series, by its number on IMDb."""
        meta = (await self._get(f"{_ADDON}/{imdb_id}.json")).get("meta") or {}
        numbers: dict[Episode, int] = {}
        for video in meta.get("videos") or []:
            season, number = _number_on_imdb(video)
            if (season and number) and (
                absolute := video.get("absoluteEpisode") or video.get("kitsuEpisode")
            ):
                numbers[Episode(season, number)] = absolute
        return numbers

    async def titles(self, kitsu_id: str) -> tuple[str, ...]:
        """The titles in Kitsu's own catalogue, including the Japanese one that trackers often use."""
        answer = await self._get(f"{_API}/anime/{kitsu_id}")
        attributes = (answer.get("data") or {}).get("attributes") or {}
        names = attributes.get("titles") or {}
        found = (attributes.get("canonicalTitle"), names.get("en"), names.get("en_jp"))
        return tuple(dict.fromkeys(title for title in found if title))

    async def find_by_mal(self, mal_id: str) -> str | None:
        """The Kitsu identifier of a MyAnimeList entry."""
        answer = await self._get(
            f"{_API}/mappings",
            **{
                "filter[external_site]": "myanimelist/anime",
                "filter[external_id]": mal_id,
                "include": "item",
            },
        )
        items = answer.get("included") or []
        return next((str(item["id"]) for item in items if item.get("type") == "anime"), None)


def _is_episode(video: dict[str, Any], episode: int) -> bool:
    return video.get("episode") == episode or str(video.get("id", "")).endswith(f":{episode}")


def _number_on_imdb(video: dict[str, Any]) -> tuple[int | None, int | None]:
    """The season is 0 for the specials, which are often a separate anime here."""
    season = video.get("imdbSeason")
    return video.get("season") if season is None else season, video.get("imdbEpisode") or video.get("episode")


def _numbers(video: dict[str, Any], episode: int) -> tuple[Episode, ...]:
    """The number on IMDb, then the one counted from the beginning of the series."""
    season = video.get("season") or 1
    on_imdb, number = _number_on_imdb(video)
    numbers = [Episode(season if on_imdb is None else on_imdb, number or episode)]
    if absolute := video.get("absoluteEpisode"):
        numbers.append(Episode(None, absolute))
    # Every Kitsu entry starts with season 1, so that one says nothing about the real season.
    if season > 1:
        numbers.append(Episode(season, episode))
    return tuple(dict.fromkeys(numbers))
