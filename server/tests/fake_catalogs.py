"""Stands in for the public catalogues: answers from a table, and notes what was asked."""

from collections.abc import Callable
from typing import Any

import httpx2 as httpx


class FakeCatalogs:
    def __init__(self) -> None:
        self.answers: dict[str, Any] = {}  # part of the address → JSON answer, or a status code
        self.requests: list[str] = []
        self.sites: dict[str, Callable[[httpx.Request], httpx.Response]] = {}  # other sites, by host

    def handle(self, request: httpx.Request) -> httpx.Response:
        if request.url.host in self.sites:
            return self.sites[request.url.host](request)
        address = httpx.QueryParams(request.url.params)
        text = f"{request.url.host}{request.url.path}?{'&'.join(f'{k}={v}' for k, v in address.items())}"
        self.requests.append(text)
        for part, answer in self.answers.items():
            if part in text:
                return httpx.Response(answer) if isinstance(answer, int) else httpx.Response(200, json=answer)
        return httpx.Response(404)

    def cinemeta(
        self, imdb_id: str, name: str, *, seasons: dict[int, int] | None = None, **meta: Any
    ) -> None:
        kind = "series" if seasons else "movie"
        videos = [
            {"season": season, "episode": number + 1}
            for season, count in (seasons or {}).items()
            for number in range(count)
        ]
        self.answers[f"v3-cinemeta.strem.io/meta/{kind}/{imdb_id}.json"] = {
            "meta": {"name": name, "videos": videos, **meta}
        }

    def wikidata(self, property_id: str, number: str, **values: str) -> None:
        row = {name: {"value": value} for name, value in values.items()}
        self.answers[f'wdt:{property_id} "{number}"'] = {"results": {"bindings": [row]}}

    def tmdb_rating(self, imdb_id: str, *, series: bool = False, adult: bool = False, **marks: str) -> None:
        """The age rating by country, e.g. `HU="16"`."""
        kind, number = "tv" if series else "movie", imdb_id.removeprefix("tt")
        self.answers[f"api.themoviedb.org/3/find/{imdb_id}?"] = {
            f"{kind}_results": [{"id": number, "adult": adult}]
        }
        if series:
            rated = [{"iso_3166_1": country, "rating": mark} for country, mark in marks.items()]
            self.answers[f"/3/tv/{number}/content_ratings?"] = {"results": rated}
        else:
            rated = [
                {"iso_3166_1": country, "release_dates": [{"certification": ""}, {"certification": mark}]}
                for country, mark in marks.items()
            ]
            self.answers[f"/3/movie/{number}/release_dates?"] = {"results": rated}
