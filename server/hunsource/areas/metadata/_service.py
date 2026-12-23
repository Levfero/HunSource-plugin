import asyncio
from collections.abc import Callable
from dataclasses import replace
from functools import partial

import httpx2 as httpx
from pydantic import BaseModel, Field

from hunsource.areas.metadata._aliases import with_alias
from hunsource.areas.metadata._model import FIRST_YEAR, Entry, Episode, Media, MediaId
from hunsource.areas.metadata.catalogs.cinemeta import Cinemeta, Description
from hunsource.areas.metadata.catalogs.kitsu import Kitsu
from hunsource.areas.metadata.catalogs.tmdb import Tmdb
from hunsource.areas.metadata.catalogs.tvmaze import TvMaze
from hunsource.areas.metadata.catalogs.wikidata import Wikidata
from hunsource.core.cache import Cache
from hunsource.core.errors import Forbidden, InvalidRequest, NotFound, Unavailable
from hunsource.core.settings import SettingsStore
from hunsource.core.texts import Text

_DAY = 24 * 3600
# From here on, an episode of "season 1" is probably counted from the beginning of a longer series.
_LONG_SEASON = 20
_NO_AGE_RATING = Text("Ennek nem ismert a korhatára, ezért nálad nem játszható le.")
_NO_TITLE = Text("Ehhez az azonosítóhoz egyik katalógus sem ad címet.")


class Catalogs(BaseModel):
    tmdb_api_key: str | None = Field(default=None, repr=False)  # optional; helps with Hungarian shows


class Metadata:
    """Answers from public catalogues. They only learn what is being looked up, nothing about the user."""

    def __init__(self, settings: SettingsStore, transport: httpx.AsyncBaseTransport | None = None) -> None:
        self._settings = settings
        self._http = httpx.AsyncClient(
            timeout=5, follow_redirects=True, headers={"User-Agent": "HunSource"}, transport=transport
        )
        self._cinemeta = Cinemeta(self._http)
        self._kitsu = Kitsu(self._http)
        self._tvmaze = TvMaze(self._http)
        self._wikidata = Wikidata(self._http)
        self._tmdb = Tmdb(self._http)
        self._media: Cache[MediaId, Media] = Cache(max_entries=5000, ttl_seconds=_DAY)
        # One with thousands of episodes takes up to 1 MB.
        self._descriptions: Cache[tuple[str, bool], Description] = Cache(max_entries=300, ttl_seconds=_DAY)
        self._ages: Cache[tuple[str, bool], int] = Cache(max_entries=5000, ttl_seconds=_DAY)
        self._absolute: Cache[str, dict[Episode, int]] = Cache(max_entries=500, ttl_seconds=_DAY)

    async def start(self) -> None:
        self._tmdb.use_key((await self._settings.load(Catalogs)).tmdb_api_key)

    async def has_tmdb_key(self) -> bool:
        return (await self._settings.load(Catalogs)).tmdb_api_key is not None

    async def set_tmdb_key(self, api_key: str | None) -> None:
        """Turns TMDb on, or off with `None`."""
        if api_key is not None:
            try:
                accepted = await self._tmdb.accepts(api_key)
            except httpx.HTTPError:
                raise Unavailable("A TMDb most nem érhető el, így a kulcs nem ellenőrizhető.") from None
            if not accepted:
                raise InvalidRequest("A TMDb nem fogadta el ezt a kulcsot.")
        await self._settings.save(Catalogs(tmdb_api_key=api_key))
        self._tmdb.use_key(api_key)

    async def close(self) -> None:
        await self._http.aclose()

    async def identify(self, media_id: MediaId) -> Media:
        """What the identifier means. For IMDb identifiers this needs no request."""
        return await self._media.get(media_id, lambda: self._identify(media_id), keep=self._if_all_answer())

    async def add_numbers(self, media: Media) -> Media:
        """Adds every other number of the episode, e.g. 892 for episode 1 of season 21."""
        if not media.imdb_ids or not media.episodes:
            return media
        description = await self._describe(media)
        if description and (by_year := _in_season_of_a_year(media.episodes[0], description)):
            media = replace(media, episodes=(by_year, *media.episodes))
        usual = media.episodes[0]
        others: list[Episode] = []
        if all(episode.season is not None for episode in media.episodes) and not usual.is_by_year:
            # Catalogues do not agree on the length of the seasons, so for anime the sum may be off by one.
            # A wrong number means a wrong episode: the catalogue of anime comes first.
            if len(media.imdb_ids) > 1 or (description is not None and description.animation):
                others = await self._numbers_of_anime(media.imdb_ids, usual)
            if not others and description:
                others = _numbers_by_season(usual, description.seasons)
        info = (
            description.episodes.get((usual.season, usual.number))
            if description and usual.season is not None
            else None
        )
        return replace(
            media,
            episodes=tuple(dict.fromkeys([*media.episodes, *others])),
            last_season=max(description.seasons, default=None) if description else None,
            aired=media.aired or (info.aired if info else None),
            episode_title=media.episode_title or (info.title if info else None),
            round_number=media.round_number or (info.round_number if info else None),
        )

    async def add_title(self, media: Media) -> Media:
        """Adds the title and the year, for a search by name."""
        if not media.imdb_ids or (description := await self._describe(media)) is None:
            return media
        titles = tuple(dict.fromkeys([*media.titles, description.title]))
        return replace(media, titles=titles, year=description.year)

    def known_title(self, media: Media) -> str | None:
        """The title, if it has already been looked up for something else."""
        if media.titles:
            return media.titles[0]
        description = (
            self._descriptions.peek((media.imdb_ids[0], media.is_series)) if media.imdb_ids else None
        )
        return description.title if description else None

    async def check_age(self, media_id: MediaId, max_age: int) -> None:
        """Raises `Forbidden` unless it is known to be meant for this age too."""
        media = await self.identify(media_id)
        for imdb_id in media.imdb_ids:
            if (age := await self._age_rating(imdb_id, media.is_series)) is not None:
                if age > max_age:
                    raise Forbidden("Ez a korhatárod fölött van ({max_age} év).", max_age=max_age)
                return
        raise Forbidden(_NO_AGE_RATING)

    async def _age_rating(self, imdb_id: str, series: bool) -> int | None:
        async def load() -> int:
            if (age := await self._tmdb.age_rating(imdb_id, series=series)) is None:
                # Not stored, so a temporary failure does not last for a day.
                raise NotFound(_NO_AGE_RATING)
            return age

        try:
            return await self._ages.get((imdb_id, series), load)
        except NotFound:
            return None

    def _if_all_answer(self) -> Callable[[object], bool]:
        """What to store: nothing if a catalogue fails from now on, so that it does not last for a day.

        If it fails for somebody else meanwhile, that only costs one more request later.
        """
        catalogs = (self._cinemeta, self._kitsu, self._tvmaze, self._wikidata, self._tmdb)
        before = [catalog.failures for catalog in catalogs]
        return lambda _: [catalog.failures for catalog in catalogs] == before

    async def _identify(self, media_id: MediaId) -> Media:
        series = media_id.episode is not None
        season = 1 if media_id.season is None else media_id.season  # 0: the specials
        episodes = (Episode(season, media_id.episode),) if media_id.episode is not None else ()
        match media_id.catalog:
            case "imdb":
                return _media(media_id.id, (), episodes)
            case "kitsu":
                return await self._find_anime(media_id.id, episodes)
            case "mal":
                if kitsu_id := await self._kitsu.find_by_mal(media_id.id):
                    return await self._find_anime(kitsu_id, episodes)
                found = await self._wikidata.find("mal", media_id.id, series=series)
            case "tvdb":
                found = await self._find_by_tvdb(media_id.id, series=series)
            case "tmdb":
                found = await self._tmdb.find(media_id.id, series=series)
                if not any(found):
                    found = await self._wikidata.find("tmdb", media_id.id, series=series)
        return _media(*found, episodes)

    async def _find_anime(self, kitsu_id: str, episodes: tuple[Episode, ...]) -> Media:
        number = episodes[0].number if episodes else None
        anime, names = await asyncio.gather(self._kitsu.find(kitsu_id, number), self._kitsu.titles(kitsu_id))
        titles = tuple(dict.fromkeys([*(anime.titles if anime else ()), *names]))
        if anime and anime.imdb_id:
            entry = Entry(titles, number) if number is not None else None
            return replace(_media(anime.imdb_id, titles, anime.episodes), entry=entry)
        for title in titles:
            if imdb_id := await self._tvmaze.find_by_title(title):
                return _media(imdb_id, titles, episodes)
        return _media(None, titles, episodes)

    async def _find_by_tvdb(self, tvdb_id: str, *, series: bool) -> tuple[str | None, tuple[str, ...]]:
        if series:
            imdb_id, title = await self._tvmaze.find_by_tvdb(tvdb_id)
            if imdb_id or title:
                return imdb_id, (title,) if title else ()
        imdb_id, titles = await self._wikidata.find("tvdb", tvdb_id, series=series)
        if imdb_id or titles:
            return imdb_id, titles
        return await self._tmdb.find_by_tvdb(tvdb_id, series=series)

    async def _describe(self, media: Media) -> Description | None:
        key = (media.imdb_ids[0], media.is_series)

        async def load() -> Description:
            if description := await self._cinemeta.describe(key[0], series=key[1]):
                return description
            # Not stored, so a temporary failure does not last for a day.
            raise NotFound(_NO_TITLE)

        try:
            return await self._descriptions.get(key, load)
        except NotFound:
            return None

    async def _numbers_of_anime(self, imdb_ids: tuple[str, ...], episode: Episode) -> list[Episode]:
        for imdb_id in imdb_ids:
            numbers = await self._absolute.get(
                imdb_id, partial(self._kitsu.absolute_numbers, imdb_id), keep=self._if_all_answer()
            )
            if (number := numbers.get(episode)) and number != episode.number:
                return [Episode(None, number)]
        return []


def _in_season_of_a_year(episode: Episode, description: Description) -> Episode | None:
    """The same episode where the seasons are years: some catalogues count them from the first one.

    E.g. season 77 of Formula 1 is 2026. For motorsports such catalogues have one episode for each weekend:
    the race, or the last one if there are more.
    """
    first = min(description.seasons, default=0)
    if first < FIRST_YEAR or not episode.season or episode.is_by_year:
        return None
    year = first + episode.season - 1
    if year not in description.seasons:
        return None
    rounds = {
        info.round_number: number
        for (season, number), info in description.episodes.items()
        if season == year and info.is_race
    }
    if not rounds:
        return Episode(year, episode.number)
    return Episode(year, rounds[episode.number]) if episode.number in rounds else None


def _media(imdb_id: str | None, titles: tuple[str, ...], episodes: tuple[Episode, ...]) -> Media:
    if not imdb_id and not titles:
        raise NotFound(_NO_TITLE)
    return Media(with_alias(imdb_id) if imdb_id else (), titles, episodes)


def _numbers_by_season(episode: Episode, seasons: dict[int, int]) -> list[Episode]:
    """Converts between numbers within a season and numbers from the beginning of the series."""
    if len(seasons) < 2 or episode.season is None:
        return []
    if episode.season in seasons:
        earlier = sum(count for season, count in seasons.items() if season < episode.season)
        return [Episode(None, earlier + episode.number)] if earlier else []
    if episode.season == 1 and episode.number > _LONG_SEASON:
        remaining = episode.number
        for season, count in seasons.items():
            if remaining <= count:
                return [Episode(season, remaining)]
            remaining -= count
    return []
