"""Serves the video to the players."""

import mimetypes
from typing import Annotated

from fastapi import APIRouter, Header, Request, Response
from fastapi.responses import StreamingResponse

from hunsource.areas.accounts import Accounts
from hunsource.areas.playback import Media, Playback
from hunsource.areas.preferences import PreferenceStore
from hunsource.areas.subtitles import Subtitles

# The system's type table differs between machines, so the important types are fixed here.
_TYPES = {
    **{".mkv": "video/x-matroska", ".mp4": "video/mp4", ".avi": "video/x-msvideo", ".ts": "video/mp2t"},
    **{".vtt": "text/vtt", ".srt": "text/plain", ".ass": "text/x-ssa", ".ssa": "text/x-ssa"},
}


def media_router(
    accounts: Accounts, playback: Playback, subtitles: Subtitles, preferences: PreferenceStore
) -> APIRouter:
    router = APIRouter(prefix="/api/{api_key}", include_in_schema=False)

    @router.api_route("/stream/{token}", methods=["GET", "HEAD"])
    async def stream(
        request: Request,
        api_key: str,
        token: str,
        range_header: Annotated[str | None, Header(alias="Range")] = None,
    ) -> Response:
        user = await accounts.by_api_key(api_key)
        wanted = await preferences.of(user.id)
        media = await playback.open(
            token,
            range_header,
            viewer=user.id,
            max_streams=user.max_streams,
            max_storage_gb=user.max_storage_gb,
            allowed_trackers=user.allowed_trackers,
            uses_cloud=user.uses_cloud,
            preload_next=wanted.preload_next,
        )
        return _serve(request, media, has_range=range_header is not None)

    @router.api_route("/subtitles/{token}/{file_name}", methods=["GET", "HEAD"])
    async def subtitle(
        request: Request,
        api_key: str,
        token: str,
        file_name: str,
        range_header: Annotated[str | None, Header(alias="Range")] = None,
    ) -> Response:
        user = await accounts.by_api_key(api_key)
        if request.method == "HEAD":  # must not start a download
            await playback.open(
                token, None, allowed_trackers=user.allowed_trackers, uses_cloud=user.uses_cloud
            )
            return Response(media_type=_content_type(file_name))
        content = await subtitles.open(
            token,
            file_name,
            range_header,
            viewer=user.id,
            may_borrow=(await preferences.of(user.id)).borrow_subtitles,
            max_storage_gb=user.max_storage_gb,
            allowed_trackers=user.allowed_trackers,
            uses_cloud=user.uses_cloud,
        )
        if not isinstance(content, bytes):
            return _serve(request, content, has_range=range_header is not None)
        return Response(content, headers={"Cache-Control": "no-store"}, media_type=_content_type(file_name))

    return router


def _serve(request: Request, media: Media, *, has_range: bool) -> Response:
    """The file, or the requested part of it, while it is being downloaded."""
    headers = {
        "Accept-Ranges": "bytes",
        "Cache-Control": "no-store, no-transform",
        "Content-Length": str(media.range.length),
    }
    if has_range:
        headers["Content-Range"] = f"bytes {media.range.start}-{media.range.end}/{media.size}"
    status = 206 if has_range else 200
    content_type = _content_type(media.name)
    if request.method == "HEAD":
        return Response(status_code=status, headers=headers, media_type=content_type)
    return StreamingResponse(media.read(), status, headers, content_type)


def _content_type(name: str) -> str:
    extension = name[name.rfind(".") :].lower()
    return _TYPES.get(extension) or mimetypes.guess_type(name)[0] or "application/octet-stream"
