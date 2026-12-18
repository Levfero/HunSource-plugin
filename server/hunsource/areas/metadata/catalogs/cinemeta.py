"""Cinemeta, the catalogue of Stremio: titles and the seasons of a series by IMDb identifier."""

import re
from collections import Counter
from dataclasses import dataclass

from hunsource.areas.metadata.catalogs.base import Catalog


@dataclass(frozen=True, slots=True)
class Description:
    title: str
    year: int | None
    animation: bool
    seasons: dict[int, int]  # number of episodes by season, without specials


class Cinemeta(Catalog):
    async def describe(self, imdb_id: str, *, series: bool) -> Description | None:
        # A few titles are only listed under the other kind.
        for kind in ("series", "movie") if series else ("movie", "series"):
            answer = await self._get(f"https://v3-cinemeta.strem.io/meta/{kind}/{imdb_id}.json")
            meta = answer.get("meta") or {}
            if title := meta.get("name"):
                year = re.search(r"\d{4}", str(meta.get("releaseInfo") or meta.get("year") or ""))
                genres = {str(genre).lower() for genre in meta.get("genres") or []}
                seasons = Counter(
                    video["season"] for video in meta.get("videos") or [] if (video.get("season") or 0) > 0
                )
                return Description(
                    title=str(title),
                    year=int(year[0]) if year else None,
                    animation=bool(genres & {"anime", "animation"}),
                    seasons=dict(sorted(seasons.items())),
                )
        return None
