"""What all catalogues share: a JSON request that is allowed to fail."""

import logging
from typing import Any

import httpx2 as httpx

from hunsource.core.log import describe

logger = logging.getLogger(__name__)


class Catalog:
    """Catalogues complement each other, so a failure means "no answer" here, not an error."""

    def __init__(self, http: httpx.AsyncClient) -> None:
        self._http = http
        self.failures = 0  # how many times there was no answer, which may change in a minute

    async def _get(self, url: str, **params: str) -> dict[str, Any]:
        """The JSON object at this address; empty if there is none or the catalogue is not available."""
        try:
            response = await self._http.get(url, params=params)
            if response.status_code == httpx.codes.NOT_FOUND:
                return {}
            if response.is_success and isinstance(data := response.json(), dict):
                return data
            logger.info("Nem válaszolt: %s %s", httpx.URL(url).host, response.status_code)
        except (httpx.HTTPError, ValueError) as error:
            logger.info("Nem válaszolt: %s %s", httpx.URL(url).host, describe(error))
        self.failures += 1
        return {}


def imdb_id_or_none(value: object) -> str | None:
    return value if isinstance(value, str) and value.startswith("tt") else None
