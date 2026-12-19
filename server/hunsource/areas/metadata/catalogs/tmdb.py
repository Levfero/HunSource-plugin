"""TMDb, the most complete catalogue for Hungarian shows. Only used with the owner's free API key."""

import httpx2 as httpx

from hunsource.areas.metadata._ages import ADULTS_ONLY, age_of
from hunsource.areas.metadata.catalogs.base import Catalog, imdb_id_or_none

_API = "https://api.themoviedb.org/3"


class Tmdb(Catalog):
    def __init__(self, http: httpx.AsyncClient) -> None:
        super().__init__(http)
        self._api_key: str | None = None

    def use_key(self, api_key: str | None) -> None:
        self._api_key = api_key

    async def accepts(self, api_key: str) -> bool:
        response = await self._http.get(f"{_API}/configuration", params={"api_key": api_key})
        return response.status_code != 401

    async def find(self, tmdb_id: str, *, series: bool) -> tuple[str | None, tuple[str, ...]]:
        """The IMDb identifier and the titles, the Hungarian one first."""
        if not self._api_key:
            return None, ()
        kind = "tv" if series else "movie"
        answer = await self._get(
            f"{_API}/{kind}/{tmdb_id}",
            api_key=self._api_key,
            append_to_response="external_ids",
            language="hu-HU",
        )
        imdb_id = imdb_id_or_none((answer.get("external_ids") or {}).get("imdb_id"))
        names = [answer.get(name) for name in ("name", "title", "original_name", "original_title")]
        return imdb_id, tuple(dict.fromkeys(name for name in names if name))

    async def find_by_tvdb(self, tvdb_id: str, *, series: bool) -> tuple[str | None, tuple[str, ...]]:
        if not self._api_key:
            return None, ()
        answer = await self._get(f"{_API}/find/{tvdb_id}", api_key=self._api_key, external_source="tvdb_id")
        for result in answer.get("tv_results" if series else "movie_results") or []:
            return await self.find(str(result["id"]), series=series)
        return None, ()

    async def age_rating(self, imdb_id: str, *, series: bool) -> int | None:
        """From which age it is meant to be watched; none if that is not known."""
        if not self._api_key:
            return None
        found = await self._get(f"{_API}/find/{imdb_id}", api_key=self._api_key, external_source="imdb_id")
        # A few titles are only listed under the other kind.
        for kind in ("tv", "movie") if series else ("movie", "tv"):
            for result in found.get(f"{kind}_results") or []:
                if result.get("adult"):
                    return ADULTS_ONLY
                return age_of(await self._ratings(kind, result["id"]))
        return None

    async def _ratings(self, kind: str, tmdb_id: int) -> dict[str, list[str]]:
        """The marks by country."""
        part = "content_ratings" if kind == "tv" else "release_dates"
        answer = await self._get(f"{_API}/{kind}/{tmdb_id}/{part}", api_key=self._api_key or "")
        ratings: dict[str, list[str]] = {}
        for country in answer.get("results") or []:
            # A movie can have several in a country: in the cinema, on disc, shortened.
            marks = [release.get("certification") for release in country.get("release_dates") or []]
            ratings[country.get("iso_3166_1", "")] = [
                mark for mark in (*marks, country.get("rating")) if mark
            ]
        return ratings
