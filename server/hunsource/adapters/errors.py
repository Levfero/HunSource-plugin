"""Turns the areas' errors into HTTP responses. The only place where this is decided."""

import logging

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from hunsource.adapters.language import language_of
from hunsource.areas.playback import RangeNotSatisfiable
from hunsource.core.errors import (
    AppError,
    Forbidden,
    InvalidRequest,
    NeedsConfirmation,
    NotAllowed,
    NotFound,
    TooMany,
    Unavailable,
)
from hunsource.core.log import describe

logger = logging.getLogger(__name__)

_STATUS: dict[type[AppError], int] = {
    InvalidRequest: 400,
    NotAllowed: 401,
    Forbidden: 403,
    NotFound: 404,
    NeedsConfirmation: 409,
    RangeNotSatisfiable: 416,
    TooMany: 429,
    Unavailable: 503,
}


def register_error_handlers(app: FastAPI) -> None:
    app.add_exception_handler(AppError, _handle)


async def _handle(request: Request, error: Exception) -> JSONResponse:
    assert isinstance(error, AppError)
    status = next((code for kind, code in _STATUS.items() if isinstance(error, kind)), 500)
    headers = {"Cache-Control": "no-store"}
    if isinstance(error, RangeNotSatisfiable):
        headers["Content-Range"] = f"bytes */{error.size}"
    if status == 503:
        headers["Retry-After"] = "5"
    if status == 500:
        logger.error("Ismeretlen alkalmazáshiba: %s", describe(error))
    return JSONResponse({"detail": error.text.to(language_of(request))}, status, headers)
