"""The Stremio add-on, used by both Stremio and Nuvio."""

import re
from collections.abc import Sequence
from typing import Any, Literal

from fastapi import APIRouter

from hunsource.areas.accounts import Accounts
from hunsource.areas.discovery import Discovery, Episode, MediaRequest, Source
from hunsource.areas.playback import Playback
from hunsource.core.errors import InvalidRequest

_MEDIA_ID = re.compile(r"(tt\d{5,10})(?::(\d{1,3}):(\d{1,4}))?", re.ASCII)


def stremio_router(
    accounts: Accounts, discovery: Discovery, playback: Playback, base_url: str, version: str
) -> APIRouter:
    router = APIRouter(prefix="/api/{api_key}/stremio")

    @router.get("/manifest.json")
    async def manifest(api_key: str) -> dict[str, Any]:
        await accounts.by_api_key(api_key)
        # Players store this on installation, so it must not contain anything that depends on the user.
        return {
            "id": "hu.hunsource-nuvio.addon",
            "name": "HunSource - Nuvio",
            "version": version,
            "description": "Saját trackereid torrentjei, letöltés közben lejátszva.",
            "types": ["movie", "series"],
            "resources": [{"name": "stream", "types": ["movie", "series"], "idPrefixes": ["tt"]}],
            "catalogs": [],
            "behaviorHints": {"configurable": False},
        }

    @router.get("/stream/{media_type}/{media_id}.json")
    async def streams(
        api_key: str, media_type: Literal["movie", "series"], media_id: str
    ) -> dict[str, list[dict[str, Any]]]:
        user = await accounts.by_api_key(api_key)
        findings = await discovery.find(_parse_media_id(media_id))
        return {
            "streams": [
                _stream(source, f"{base_url}/api/{user.api_key}/stream/{playback.token(source)}")
                for source in findings.sources
            ]
            + [
                {"name": "⚠️ HunSource", "description": problem, "externalUrl": base_url}
                for problem in findings.problems
            ]
        }

    return router


def _parse_media_id(media_id: str) -> MediaRequest:
    found = _MEDIA_ID.fullmatch(media_id)
    if not found:
        raise InvalidRequest("Ismeretlen médiaazonosító.")
    imdb_id, season, episode = found.groups()
    return MediaRequest(imdb_id, Episode(int(season), int(episode)) if season else None)


def _stream(source: Source, url: str) -> dict[str, Any]:
    quality = source.quality
    title = [f"{quality.resolution}p" if quality.resolution else "?", "HDR" if quality.hdr else None]
    origin = [f"🧲 {', '.join(source.trackers)}", f"👥 {source.seeders}", f"💾 {_size(source.file.size)}"]
    details = ["🇭🇺 Magyar" if quality.hungarian else None, quality.source]
    lines = [_joined(origin), _joined(details), f"📁 {source.file.name}"]
    return {
        "name": _joined(title),
        "description": "\n".join(line for line in lines if line),
        "url": url,
        "behaviorHints": {
            # For the next episode the player continues with this same torrent.
            "bingeGroup": f"{source.tracker_id}-{source.torrent_id}",
            "filename": source.file.name,
            "videoSize": source.file.size,
        },
    }


def _joined(parts: Sequence[str | None]) -> str:
    return " | ".join(part for part in parts if part)


def _size(size: int) -> str:
    gib = size / 1024**3
    return f"{gib:.2f} GiB" if gib >= 1 else f"{size / 1024**2:.0f} MiB"
