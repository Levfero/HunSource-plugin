"""Serves the built web interface. Its source is in the `web` folder."""

import logging
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import PlainTextResponse
from fastapi.staticfiles import StaticFiles
from starlette.responses import Response
from starlette.types import Scope

logger = logging.getLogger(__name__)

_HEADERS = {
    "Content-Security-Policy": "default-src 'self'; img-src 'self' data:; frame-ancestors 'none'; "
    "base-uri 'none'; form-action 'self'",
    "Referrer-Policy": "no-referrer",
    "X-Content-Type-Options": "nosniff",
}


def add_pages(app: FastAPI, folder: Path) -> None:
    """Call it last: it answers everything that nothing else did."""
    if (folder / "index.html").is_file():
        app.mount("/", _Pages(directory=folder, html=True))
        return
    logger.warning("A webes felület nincs lefordítva.")

    @app.get("/", include_in_schema=False)
    async def missing() -> PlainTextResponse:
        return PlainTextResponse("A HunSource fut, de a webes felület nincs lefordítva.")


class _Pages(StaticFiles):
    async def get_response(self, path: str, scope: Scope) -> Response:
        # Earlier versions served the logo at `/icon.png`; keep it working alongside `/logo.png`.
        target = "logo.png" if path == "icon.png" else path
        response = await super().get_response(target, scope)
        response.headers.update(_HEADERS)
        # The names of the files in `assets` change together with their contents.
        is_lasting = target.replace("\\", "/").startswith("assets/")
        response.headers["Cache-Control"] = (
            "public, max-age=31536000, immutable" if is_lasting else "no-cache"
        )
        return response
