"""Serves the video to the players."""

import mimetypes
from typing import Annotated

from fastapi import APIRouter, Header, Request, Response
from fastapi.responses import StreamingResponse

from hunsource.areas.accounts import Accounts
from hunsource.areas.playback import Playback

# The system's type table differs between machines, so the important types are fixed here.
_TYPES = {".mkv": "video/x-matroska", ".mp4": "video/mp4", ".avi": "video/x-msvideo", ".ts": "video/mp2t"}


def media_router(accounts: Accounts, playback: Playback) -> APIRouter:
    router = APIRouter(prefix="/api/{api_key}")

    @router.api_route("/stream/{token}", methods=["GET", "HEAD"])
    async def stream(
        request: Request,
        api_key: str,
        token: str,
        range_header: Annotated[str | None, Header(alias="Range")] = None,
    ) -> Response:
        await accounts.by_api_key(api_key)
        media = await playback.open(token, range_header)
        headers = {
            "Accept-Ranges": "bytes",
            "Cache-Control": "no-store, no-transform",
            "Content-Length": str(media.range.length),
        }
        if range_header is not None:
            headers["Content-Range"] = f"bytes {media.range.start}-{media.range.end}/{media.size}"
        status = 200 if range_header is None else 206
        content_type = _content_type(media.name)
        if request.method == "HEAD":
            return Response(status_code=status, headers=headers, media_type=content_type)
        return StreamingResponse(media.read(), status, headers, content_type)

    return router


def _content_type(name: str) -> str:
    extension = name[name.rfind(".") :].lower()
    return _TYPES.get(extension) or mimetypes.guess_type(name)[0] or "application/octet-stream"
