"""For the Kodi add-on of StremHU (plugin.video.stremhu): its addresses, with the names that it expects."""

from datetime import UTC
from typing import Any

from fastapi import APIRouter, Request
from fastapi.responses import RedirectResponse

from hunsource.adapters.address import Addresses
from hunsource.adapters.stremio import filter_by_quota
from hunsource.areas.accounts import Accounts
from hunsource.areas.discovery import Discovery, Quality, Source
from hunsource.areas.metadata import MediaId
from hunsource.areas.playback import Playback
from hunsource.areas.preferences import PreferenceStore, arrange, best_few
from hunsource.areas.retention import Retention
from hunsource.core.errors import InvalidRequest

# Our code, the one of the add-on, and what it shows.
_LANGUAGES = {"hun": ("hun", "Hun"), "eng": ("eng", "Eng"), "jpn": ("jap", "Jap")}
_SPATIAL = ("Atmos", "DTS:X")


def kodi_router(
    accounts: Accounts,
    discovery: Discovery,
    playback: Playback,
    retention: Retention,
    preferences: PreferenceStore,
    addresses: Addresses,
) -> APIRouter:
    router = APIRouter(include_in_schema=False)

    @router.post("/api/auth/pair/init")
    async def start_pairing() -> dict[str, str]:
        pairing = accounts.pairings.start()
        return {
            "userCode": pairing.user_code,
            "deviceCode": pairing.device_code,
            "expiresAt": pairing.expires_at.replace(tzinfo=UTC).isoformat(),
        }

    @router.get("/api/auth/pair/status/{device_code}")
    async def pairing_status(device_code: str) -> dict[str, str | None]:
        pairing = accounts.pairings.find(device_code)
        if pairing is None:
            return {"status": "expired", "token": None}
        if pairing.user_id is None:
            return {"status": "pending", "token": None}
        return {"status": "linked", "token": (await accounts.get(pairing.user_id)).api_key}

    @router.get("/activate")
    async def activate() -> RedirectResponse:
        """The add-on tells the user to open this address."""
        return RedirectResponse("/#/eszkoz")

    @router.get("/api/{api_key}/kodi/imdb/{imdb_id}/streams")
    async def streams(
        request: Request, api_key: str, imdb_id: str, season: int | None = None, episode: int | None = None
    ) -> dict[str, list[Any]]:
        user = await accounts.by_api_key(api_key)
        if not (imdb_id.startswith("tt") and imdb_id[2:].isdecimal() and len(imdb_id) <= 12):
            raise InvalidRequest("Ismeretlen médiaazonosító.")
        media_id = MediaId("imdb", imdb_id)
        if season is not None and episode is not None:
            media_id = MediaId("imdb", imdb_id, season, episode)
        wanted = await preferences.of(user.id)
        everything = await discovery.find(
            media_id, max_age=user.max_age, allowed_trackers=user.allowed_trackers
        )
        in_cloud = await playback.in_cloud(everything.sources)
        findings = arrange(everything, wanted, in_cloud)
        all_choices = await playback.choices(user.id, findings.sources, in_cloud)
        choices, quota_warning = filter_by_quota(all_choices, user, retention)
        problems = findings.problems + ((quota_warning,) if quota_warning is not None else ())
        if storage_problem := await retention.storage_problem():
            problems += (storage_problem,)
        address = f"{addresses.of(request)}/api/{user.api_key}/stream"
        return {
            "streams": [
                _stream(choice.source, f"{address}/{playback.token(choice.source, choice.source.file)}")
                for choice in best_few(choices, wanted)
            ],
            "errors": [problem.to(wanted.text_language) for problem in problems],
        }

    return router


def _stream(source: Source, url: str) -> dict[str, Any]:
    tracker = {"id": source.tracker_id, "name": ", ".join(source.trackers), "url": "", "detailsPath": ""}
    return {
        "torrentName": source.file.path.partition("/")[0],
        "fileName": source.file.name,
        "seeders": source.seeders,
        "size": f"{source.file.size / 1024**3:.2f} GiB",
        "indexer": tracker | {"requiresFullDownload": False, "supportsTotp": False},
        "mediaAttributes": _attributes(source.quality),
        "url": url,
    }


def _attributes(quality: Quality) -> list[dict[str, str]]:
    # What it is about, the identifier, the text.
    found = [("language", *_LANGUAGES.get(code, (code, code))) for code in quality.audio]
    if quality.resolution:
        found.append(("resolution", f"{quality.resolution}p", f"{quality.resolution}p"))
    if quality.dolby_vision:
        found.append(("video-quality", "dolby-vision", "Dolby Vision"))
    elif quality.hdr:
        found.append(("video-quality", "hdr10", "HDR"))
    for about, text in (("source", quality.source), ("video-codec", quality.codec)):
        if text:
            found.append((about, text.lower(), text))
    if quality.sound:
        about = "audio-spatial" if quality.sound in _SPATIAL else "audio-quality"
        found.append((about, quality.sound.lower(), quality.sound))
    if quality.channels:
        found.append(("audio-channels", quality.channels, quality.channels))
    return [
        {"id": identifier, "name": text, "shortName": text, "preferenceId": about}
        for about, identifier, text in found
    ]
