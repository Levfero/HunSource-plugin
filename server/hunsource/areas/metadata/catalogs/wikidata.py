"""Wikidata: links the identifiers of other catalogues to IMDb, with Hungarian titles."""

from typing import Literal

from hunsource.areas.metadata.catalogs.base import Catalog, imdb_id_or_none

# The properties that hold each catalogue's identifier: series, then movies.
_PROPERTIES = {"tvdb": ("P4835", "P12196"), "tmdb": ("P4983", "P4947"), "mal": ("P4086",)}


class Wikidata(Catalog):
    async def find(
        self, catalog: Literal["tvdb", "tmdb", "mal"], id: str, *, series: bool
    ) -> tuple[str | None, tuple[str, ...]]:
        """The IMDb identifier and the titles, the Hungarian one first."""
        properties = _PROPERTIES[catalog]
        # Both kinds have identifiers of their own, so the same number may mean two different works.
        for property_id in properties if series else reversed(properties):
            query = (
                f'SELECT ?imdb ?hu ?en WHERE {{ ?item wdt:{property_id} "{id}". '
                "OPTIONAL { ?item wdt:P345 ?imdb. } "
                'OPTIONAL { ?item rdfs:label ?hu FILTER(LANG(?hu) = "hu") } '
                'OPTIONAL { ?item rdfs:label ?en FILTER(LANG(?en) = "en") } } LIMIT 1'
            )
            answer = await self._get("https://query.wikidata.org/sparql", format="json", query=query)
            for row in (answer.get("results") or {}).get("bindings") or []:
                values = {name: cell.get("value") for name, cell in row.items()}
                titles = tuple(title for title in (values.get("hu"), values.get("en")) if title)
                return imdb_id_or_none(values.get("imdb")), titles
        return None, ()
