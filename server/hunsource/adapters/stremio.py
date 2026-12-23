"""The Stremio add-on, used by both Stremio and Nuvio."""

import logging
import re
import sys
from collections.abc import Sequence
from typing import Any, Literal
from urllib.parse import parse_qsl, quote

from fastapi import APIRouter, Request
from fastapi.responses import RedirectResponse

from hunsource.adapters.address import Addresses
from hunsource.adapters.catalog import NO_AGE_RATING, TORRENT_PREFIXES, catalogs_for, parse_torrent_id
from hunsource.areas.accounts import Accounts, User
from hunsource.areas.cards import draw
from hunsource.areas.discovery import Discovery, Findings, Source
from hunsource.areas.metadata import MediaId
from hunsource.areas.playback import Choice, Playback
from hunsource.areas.preferences import Preferences, PreferenceStore, arrange, best_few
from hunsource.areas.retention import Retention
from hunsource.areas.subtitles import Offer, Subtitles
from hunsource.areas.vpn import Vpn
from hunsource.core.errors import InvalidRequest
from hunsource.core.texts import Language, Text

logger = logging.getLogger(__name__)

_WITH_SEASON = re.compile(r"(tt|tmdb:|tvdb:)(\d{1,10})(?::(\d{1,4}):(\d{1,4}))?", re.ASCII)
_ANIME = re.compile(r"(kitsu|mal):(\d{1,10})(?::(\d{1,4}))?", re.ASCII)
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
    retention: Retention,
    subtitles: Subtitles,
    preferences: PreferenceStore,
    vpn: Vpn,
    addresses: Addresses,
    version: str,
) -> APIRouter:
    router = APIRouter(prefix="/api/{api_key}/stremio", include_in_schema=False)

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
            "id": "hu.hunsource-nuvio.addon",  # players know the installed add-on by this, so it stays
            "name": "HunSource",
            "version": version,
            "logo": f"{addresses.of(request)}/logo.png",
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
            "catalogs": catalogs_for(language),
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
        everything = await _find_for_user(discovery, user, media_id)
        in_cloud = await playback.in_cloud(everything.sources)
        # What was chosen by name is wanted, whatever the preferences say.
        findings = everything if parse_torrent_id(media_id) else arrange(everything, wanted, in_cloud)
        problems = findings.problems
        if vpn.blocks_traffic:
            problems += (
                Text("A VPN most nem kapcsolódik: új letöltés nem indul, csak az megy, ami már megvan."),
            )
        if storage_problem := await retention.storage_problem():
            problems += (storage_problem,)
        all_choices = await playback.choices(user.id, findings.sources, in_cloud)
        choices, quota_warning = filter_by_quota(all_choices, user, retention)
        if quota_warning is not None:
            problems += (quota_warning,)
        storage_info = (
            [await _storage_card(user, retention, discovery, wanted, base_url)]
            if choices and wanted.show_storage and quota_warning is None
            else []
        )
        return {
            "streams": [
                _stream(
                    choice,
                    f"{base_url}/api/{user.api_key}/stream/{_token(playback, choice.source)}",
                    wanted,
                )
                | {"subtitles": offer_subtitles(request, user, choice.source, everything, wanted)}
                for choice in best_few(choices, wanted)
            ]
            + [
                {
                    "name": "⚠️ HunSource",
                    "description": problem.to(wanted.text_language),
                    "externalUrl": base_url,
                }
                for problem in problems
            ]
            + storage_info
        }

    @router.get("/subtitles/{media_type}/{media_id}.json")
    @router.get("/subtitles/{media_type}/{media_id}/{extra:path}.json")
    async def subtitles_of_played(
        request: Request, api_key: str, media_type: MediaType, media_id: str, extra: str = ""
    ) -> dict[str, list[dict[str, str]]]:
        user = await accounts.by_api_key(api_key)
        findings = await _find_for_user(discovery, user, media_id)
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
    logger.warning("Nem értelmezhető azonosító a lejátszótól: %r", text[:80])
    raise InvalidRequest("Ismeretlen médiaazonosító.")


def filter_by_quota(
    choices: Sequence[Choice], user: User, retention: Retention
) -> tuple[list[Choice], Text | None]:
    """Leaves out sources that do not fit in the user's remaining storage quota, and explains why."""
    if user.max_storage_gb is None:
        return list(choices), None
    quota = retention.quota(user.id, user.max_storage_gb)
    fitting = [
        choice
        for choice in choices
        if choice.in_cloud
        or quota.fits(
            choice.source.info_hash,
            choice.source.tracker_id,
            choice.source.file.index,
            choice.source.file.size,
            choice.source.torrent_size,
        )
    ]
    if len(fitting) == len(choices):
        return fitting, None
    used_bytes = retention.used_bytes(user.id)
    limit_bytes = user.max_storage_gb * 1024**3
    used = _format_gib(used_bytes)
    if used_bytes >= limit_bytes:
        warning = Text(
            "Betelt a tárhelykereted ({used} / {limit} GiB): "
            "új letöltés nem indul, csak az megy, ami már megvan.",
            used=used,
            limit=user.max_storage_gb,
        )
    else:
        warning = Text(
            "A tárhelykeretedből {left} GiB maradt ({used} / {limit} GiB), "
            "ezért a nagyobb találatok rejtve vannak.",
            left=_format_gib(limit_bytes - used_bytes),
            used=used,
            limit=user.max_storage_gb,
        )
    return fitting, warning


async def _storage_card(
    user: User, retention: Retention, discovery: Discovery, wanted: Preferences, base_url: str
) -> dict[str, str]:
    """Always-visible summary of storage and configured tracker health at the bottom of the stream list."""
    language = wanted.text_language
    if user.max_storage_gb is not None:
        used_bytes = retention.used_bytes(user.id)
        limit_bytes = user.max_storage_gb * 1024**3
        left_bytes = max(0, limit_bytes - used_bytes)
        body = _limited_storage(used_bytes, limit_bytes, left_bytes, language)
    else:
        policy = await retention.policy()
        used_bytes = retention.total_used_bytes()
        disk_free = retention.free_space()
        if policy.max_storage_gb is not None:
            limit_bytes = policy.max_storage_gb * 1024**3
            left_bytes = min(disk_free, max(0, limit_bytes - used_bytes))
            body = _limited_storage(used_bytes, limit_bytes, left_bytes, language)
        else:
            body = Text(
                "🟢 {free} szabad a szerveren\n📦 {used} letöltött torrent",
                free=_format_space(disk_free),
                used=_format_space(used_bytes),
            ).to(language)
    if trackers_line := _tracker_status_line(discovery, user):
        body = f"{body}\n{trackers_line}"
    return {"name": "💾 HunSource", "description": body, "externalUrl": base_url}


def _tracker_status_line(discovery: Discovery, user: User) -> str:
    configured = [
        tracker
        for tracker in discovery.trackers()
        if tracker.username is not None and user.allows_tracker(tracker.id)
    ]
    return " · ".join(f"{'🔴' if tracker.problem else '🟢'} {tracker.name}" for tracker in configured)


def _limited_storage(used_bytes: int, limit_bytes: int, left_bytes: int, language: Language) -> str:
    pct = min(100, (used_bytes * 100) // max(limit_bytes, 1))
    filled = round(pct / 10)
    bar = "▓" * filled + "░" * (10 - filled)
    dot = "🔴" if pct >= 95 else "🟡" if pct >= 75 else "🟢"
    return Text(
        "{bar} {pct}%\n📦 {used} / {limit} · {dot} {left} szabad",
        bar=bar,
        pct=pct,
        used=_format_space(used_bytes),
        limit=_format_space(limit_bytes),
        dot=dot,
        left=_format_space(left_bytes),
    ).to(language)


def _format_space(amount: int) -> str:
    if amount >= 1024**4:
        return f"{amount / 1024**4:.1f} TiB"
    return f"{amount / 1024**3:.1f} GiB"


async def _find_for_user(discovery: Discovery, user: User, media_id: str) -> Findings:
    if chosen := parse_torrent_id(media_id):
        if user.max_age is not None:
            return Findings((), (NO_AGE_RATING,))
        if not user.allows_tracker(chosen[0]):
            return Findings((), (Text("Ez a tracker nálad nem érhető el."),))
        return await discovery.find_listed(*chosen)
    return await discovery.find(
        _parse_media_id(media_id), max_age=user.max_age, allowed_trackers=user.allowed_trackers
    )


def _format_gib(amount: int) -> str:
    return f"{amount / 1024**3:.1f}"


def _token(playback: Playback, source: Source) -> str:
    return playback.token(source, source.file)


def _stream(choice: Choice, url: str, wanted: Preferences) -> dict[str, Any]:
    source = choice.source
    card = draw(wanted.card, choice, language=wanted.text_language, favourites=wanted.languages)
    return {
        "name": card.name,
        "description": card.description,
        "url": url,
        "behaviorHints": {
            # For the next episode the player continues with this same torrent.
            "bingeGroup": f"{source.tracker_id}-{source.torrent_id}",
            "filename": source.file.name,
            "videoSize": source.file.size,
        },
    }
