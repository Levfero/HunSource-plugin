"""The Stremio add-on, used by both Stremio and Nuvio."""

import re
from collections.abc import Sequence
from typing import Any, Literal

from fastapi import APIRouter

from hunsource.areas.accounts import Accounts
from hunsource.areas.discovery import Discovery, Source
from hunsource.areas.metadata import MediaId
from hunsource.areas.playback import Playback
from hunsource.core.errors import InvalidRequest

_WITH_SEASON = re.compile(r"(tt|tmdb:|tvdb:)(\d{1,10})(?::(\d{1,3}):(\d{1,4}))?", re.ASCII)
_ANIME = re.compile(r"(kitsu|mal):(\d{1,10})(?::(\d{1,4}))?", re.ASCII)
_TYPES = ["movie", "series", "anime"]
_ID_PREFIXES = ["tt", "tmdb:", "tvdb:", "kitsu:", "mal:", "anime:"]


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
            "types": _TYPES,
            "resources": [{"name": "stream", "types": _TYPES, "idPrefixes": _ID_PREFIXES}],
            "catalogs": [],
            "behaviorHints": {"configurable": False},
        }

    @router.get("/stream/{media_type}/{media_id}.json")
    async def streams(
        api_key: str, media_type: Literal["movie", "series", "anime"], media_id: str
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


def _parse_media_id(text: str) -> MediaId:
    text = text.removeprefix("anime:")  # some catalogues put this in front of the real identifier
    if found := _WITH_SEASON.fullmatch(text):
        catalog, number, season, episode = found.groups()
        numbers = (int(season), int(episode)) if season else (None, None)
        if catalog == "tt":
            return MediaId("imdb", f"tt{number}", *numbers)
        return MediaId("tmdb" if catalog == "tmdb:" else "tvdb", number, *numbers)
    if found := _ANIME.fullmatch(text):
        catalog, number, episode = found.groups()
        number_in_entry = int(episode) if episode else None
        return MediaId("kitsu" if catalog == "kitsu" else "mal", number, episode=number_in_entry)
    raise InvalidRequest("Ismeretlen médiaazonosító.")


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
