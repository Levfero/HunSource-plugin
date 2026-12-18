"""TVmaze, a catalogue of series that also knows their identifiers elsewhere."""

from hunsource.areas.metadata.catalogs.base import Catalog, imdb_id_or_none


class TvMaze(Catalog):
    async def find_by_tvdb(self, tvdb_id: str) -> tuple[str | None, str | None]:
        """The IMDb identifier and the title of a series on TheTVDB."""
        show = await self._get("https://api.tvmaze.com/lookup/shows", thetvdb=tvdb_id)
        return imdb_id_or_none((show.get("externals") or {}).get("imdb")), show.get("name")

    async def find_by_title(self, title: str) -> str | None:
        """The IMDb identifier of the series that fits the title best."""
        show = await self._get("https://api.tvmaze.com/singlesearch/shows", q=title)
        return imdb_id_or_none((show.get("externals") or {}).get("imdb"))
