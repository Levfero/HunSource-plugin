"""The Stremio add-on, used by both Stremio and Nuvio."""

import re
import sys
from collections.abc import Sequence
from typing import Any, Literal
from urllib.parse import parse_qsl, quote

from fastapi import APIRouter, Request
from fastapi.responses import RedirectResponse

from hunsource.adapters.address import Addresses
from hunsource.adapters.catalog import CATALOGS, TORRENT_PREFIXES, parse_torrent_id
from hunsource.areas.accounts import Accounts, User
from hunsource.areas.discovery import Discovery, Findings, Source
from hunsource.areas.metadata import MediaId
from hunsource.areas.playback import Choice, Playback
from hunsource.areas.preferences import Preferences, PreferenceStore, arrange
from hunsource.areas.subtitles import Offer, Subtitles
from hunsource.areas.vpn import Vpn
from hunsource.core.errors import InvalidRequest
from hunsource.core.texts import Language, Text

_WITH_SEASON = re.compile(r"(tt|tmdb:|tvdb:)(\d{1,10})(?::(\d{1,3}):(\d{1,4}))?", re.ASCII)
_ANIME = re.compile(r"(kitsu|mal):(\d{1,10})(?::(\d{1,4}))?", re.ASCII)
_LANGUAGES = {
    "hun": Text("🇭🇺 Magyar"),
    "eng": Text("🇬🇧 Angol"),
    "jpn": Text("🇯🇵 Japán"),
    "kor": Text("🇰🇷 Koreai"),
    "ger": Text("🇩🇪 Német"),
    "fre": Text("🇫🇷 Francia"),
    "spa": Text("🇪🇸 Spanyol"),
    "ita": Text("🇮🇹 Olasz"),
}
type MediaType = Literal["movie", "series", "anime"]
_TYPES = ["movie", "series", "anime"]
_ID_PREFIXES = ["tt", "tmdb:", "tvdb:", "kitsu:", "mal:", "anime:", *TORRENT_PREFIXES]


# Nuvio's own apps can show styled subtitles, and choose the first one by themselves. The number is the size
# of the largest one to put first: animated signs of tens of megabytes are too much for phones and TVs.
_SHOWS_STYLES = {"nuvio/": 16 * 1024 * 1024, "okhttp/": sys.maxsize}


def stremio_router(
    accounts: Accounts,
    discovery: Discovery,
    playback: Playback,
    subtitles: Subtitles,
    preferences: PreferenceStore,
    vpn: Vpn,
    addresses: Addresses,
    version: str,
) -> APIRouter:
    router = APIRouter(prefix="/api/{api_key}/stremio", include_in_schema=False)

    async def find(media_id: str) -> Findings:
        if chosen := parse_torrent_id(media_id):
            return await discovery.find_listed(*chosen)
        return await discovery.find(_parse_media_id(media_id))

    def offer_subtitles(
        request: Request, user: User, source: Source, findings: Findings, wanted: Preferences
    ) -> list[dict[str, str]]:
        agent = request.headers.get("user-agent", "").lower()
        largest_styled = next((size for name, size in _SHOWS_STYLES.items() if agent.startswith(name)), None)
        found: list[dict[str, str]] = []
        for offer in _ordered(
            subtitles.offers(source, findings, may_borrow=wanted.borrow_subtitles), largest_styled or 0
        ):
            token = playback.token(offer.source, offer.subtitle.file)
            url = f"{addresses.of(request)}/api/{user.api_key}/subtitles/{token}/{quote(offer.file_name)}"
            # Nuvio's apps only recognise a subtitle they already have if the identifier is its address.
            # Others may show the identifier on screen, and the address contains the user's key.
            short_id = f"{offer.source.torrent_id}-{offer.subtitle.file.index}-{offer.file_name[-3:]}"
            found.append(
                {
                    "id": url if largest_styled else short_id,
                    "url": url,
                    "lang": "hun",
                    "label": offer.label.to(wanted.text_language),
                }
            )
        return found

    @router.get("/manifest.json")
    async def manifest(request: Request, api_key: str) -> dict[str, Any]:
        user = await accounts.by_api_key(api_key)
        language = (await preferences.of(user.id)).text_language
        # Players store this on installation, so it must not contain anything whose change would matter.
        return {
            "id": "hu.hunsource-nuvio.addon",
            "name": "HunSource",
            "version": version,
            "logo": f"{addresses.of(request)}/icon.png",
            "description": Text("Saját trackereid torrentjei, letöltés közben lejátszva.").to(language),
            "types": _TYPES,
            "resources": [
                {"name": name, "types": _TYPES, "idPrefixes": _ID_PREFIXES}
                for name in ("stream", "subtitles")
            ]
            + [
                "catalog",
                {"name": "meta", "types": ["movie", "series"], "idPrefixes": TORRENT_PREFIXES},
            ],
            "catalogs": CATALOGS,
            "behaviorHints": {"configurable": True},
        }

    @router.get("/configure")
    async def configure() -> RedirectResponse:
        """Players open this address from the settings button of the add-on."""
        return RedirectResponse("/#/lista")

    @router.get("/stream/{media_type}/{media_id}.json")
    async def streams(
        request: Request, api_key: str, media_type: MediaType, media_id: str
    ) -> dict[str, list[dict[str, Any]]]:
        user = await accounts.by_api_key(api_key)
        base_url = addresses.of(request)
        wanted = await preferences.of(user.id)
        everything = await find(media_id)
        # What was chosen by name is wanted, whatever the preferences say.
        findings = everything if parse_torrent_id(media_id) else arrange(everything, wanted)
        problems = findings.problems
        if vpn.blocks_traffic:
            problems += (Text("A VPN most nem kapcsolódik: csak az játszható le, ami már letöltődött."),)
        return {
            "streams": [
                _stream(
                    choice,
                    f"{base_url}/api/{user.api_key}/stream/{_token(playback, choice.source)}",
                    wanted.text_language,
                )
                | {"subtitles": offer_subtitles(request, user, choice.source, everything, wanted)}
                for choice in await playback.choices(user.id, findings.sources)
            ]
            + [
                {
                    "name": "⚠️ HunSource",
                    "description": problem.to(wanted.text_language),
                    "externalUrl": base_url,
                }
                for problem in problems
            ]
        }

    @router.get("/subtitles/{media_type}/{media_id}.json")
    @router.get("/subtitles/{media_type}/{media_id}/{extra:path}.json")
    async def subtitles_of_played(
        request: Request, api_key: str, media_type: MediaType, media_id: str, extra: str = ""
    ) -> dict[str, list[dict[str, str]]]:
        user = await accounts.by_api_key(api_key)
        findings = await find(media_id)
        # Subtitles of a different release would be out of sync, so nothing is better than a guess.
        played = _find_played(findings.sources, request) or await playback.now_playing(
            user.id, findings.sources
        )
        if played is None and len(findings.sources) == 1:
            played = findings.sources[0]
        if played is None:
            return {"subtitles": []}
        wanted = await preferences.of(user.id)
        return {"subtitles": offer_subtitles(request, user, played, findings, wanted)}

    return router


def _find_played(sources: Sequence[Source], request: Request) -> Source | None:
    """Some players tell the name and the size of the video, e.g. `/filename=a.mkv&videoSize=123.json`."""
    # The raw address, because an encoded `&` may be part of the file's name.
    last_part = request.scope["raw_path"].decode("ascii", "replace").rpartition("/")[2]
    details = dict(parse_qsl(last_part.removesuffix(".json")))
    name, size = details.get("filename"), details.get("videoSize")
    if not name and not size:
        return None
    matching = [
        source
        for source in sources
        if (not name or source.file.name == name) and (not size or str(source.file.size) == size)
    ]
    return matching[0] if matching else None


def _ordered(offers: list[Offer], largest_styled: int) -> list[Offer]:
    """Puts the styled original before its converted version, unless it is too large for the player."""
    ordered: list[Offer] = []
    for offer in offers:
        goes_first = offer.is_styled and offer.subtitle.file.size <= largest_styled
        ordered.insert(len(ordered) - goes_first, offer)
    return ordered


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


def _token(playback: Playback, source: Source) -> str:
    return playback.token(source, source.file)


def _stream(choice: Choice, url: str, language: Language) -> dict[str, Any]:
    source = choice.source
    quality = source.quality
    state = (
        Text("⚡ Letöltve")
        if choice.downloaded
        else Text("🕒 Legutóbb használt")
        if choice.last_used
        else None
    )
    picture = "DV" if quality.dolby_vision else "HDR" if quality.hdr else None
    title = [f"{quality.resolution}p" if quality.resolution else "?", picture, state and state.to(language)]
    origin = [f"🧲 {', '.join(source.trackers)}", f"👥 {source.seeders}", f"💾 {_size(source.file.size)}"]
    has_subtitle = source.subtitles or "hun" in source.embedded_subtitles
    languages = ", ".join(_LANGUAGES.get(code, Text(code)).to(language) for code in quality.audio)
    sound = " ".join(part for part in (quality.sound, quality.channels) if part)
    details = [languages or None, Text("💬 Magyar felirat").to(language) if has_subtitle else None]
    details += [quality.source, quality.codec, sound or None]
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
