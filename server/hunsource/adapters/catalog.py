"""Search from the player and browse downloaded torrents: even if no external catalogue knows them."""

import re
from functools import partial
from typing import Any, Literal
from urllib.parse import parse_qsl

from fastapi import APIRouter, Request

from hunsource.adapters.address import Addresses
from hunsource.adapters.reach import NOT_YOUR_TRACKER, reaches, search_for
from hunsource.adapters.results import NO_AGE_RATING
from hunsource.areas.accounts import Accounts, User
from hunsource.areas.discovery import Discovery, Listing
from hunsource.areas.playback import Playback
from hunsource.areas.preferences import PreferenceStore
from hunsource.areas.retention import Retention
from hunsource.core.cache import Cache
from hunsource.core.errors import Forbidden, InvalidRequest, NotFound
from hunsource.core.sizes import gibibytes
from hunsource.core.texts import Language, Text

# `hunsource:<tracker>:<torrent>[:<file>]`. Players may still remember the ones of StremHU Source.
TORRENT_PREFIXES = ["hunsource:", "stremhu-source:"]
_TORRENT = re.compile(
    r"(?:hunsource|stremhu-source):([a-z0-9_-]{1,40}):([\w-]{1,80})(?::(\d{1,6}))?", re.ASCII
)
_SEARCH = "search"
_DOWNLOADED = "downloaded"
# Players want a date for every episode, but a torrent does not tell it.
_SOME_DAY = "2000-01-01T00:00:00.000Z"

type Kind = Literal["movie", "series"]
type _Listings = Cache[tuple[str, str], Listing]  # by tracker and torrent


def catalogs_for(language: Language) -> list[dict[str, Any]]:
    """Part of the manifest. Players store it, so it does not depend on user toggles."""
    downloaded_name = Text("HunSource – Letöltve").to(language)
    return [
        *[
            {
                "type": kind,
                "id": _SEARCH,
                "name": "HunSource",
                "extra": [{"name": "search", "isRequired": True}],
            }
            for kind in ("movie", "series")
        ],
        *[
            {"type": kind, "id": _DOWNLOADED, "name": downloaded_name, "extra": []}
            for kind in ("movie", "series")
        ],
    ]


def parse_torrent_id(text: str) -> tuple[str, str, int | None] | None:
    """The tracker, the torrent and the file in one of our own identifiers."""
    if (found := _TORRENT.fullmatch(text)) is None:
        return None
    tracker_id, torrent_id, file_index = found.groups()
    return tracker_id, torrent_id, int(file_index) if file_index else None


def extra_of(request: Request) -> dict[str, str]:
    """What the player tells in the last part of the address, e.g. `/filename=a.mkv&videoSize=123.json`."""
    # The raw address, because an encoded `&` may be a part of the value.
    last_part = request.scope["raw_path"].decode("ascii", "replace").rpartition("/")[2]
    return dict(parse_qsl(last_part.removesuffix(".json")))


def catalog_router(
    accounts: Accounts,
    preferences: PreferenceStore,
    discovery: Discovery,
    playback: Playback,
    retention: Retention,
    addresses: Addresses,
) -> APIRouter:
    router = APIRouter(prefix="/api/{api_key}/stremio", include_in_schema=False)
    # Players ask for the list whenever they are opened, and reading hundreds of .torrent files takes long.
    # What it shows of them never changes, except that the IMDb identifier may turn out later.
    listings: _Listings = Cache(max_entries=5000, ttl_seconds=3600)

    @router.get("/catalog/{kind}/{catalog_id}.json")
    @router.get("/catalog/{kind}/{catalog_id}/{extra:path}.json")
    async def catalog(
        request: Request, api_key: str, kind: Kind, catalog_id: str, extra: str = ""
    ) -> dict[str, list[dict[str, Any]]]:
        user = await accounts.by_api_key(api_key)
        wanted = await preferences.of(user.id)
        if catalog_id == _DOWNLOADED:
            if user.max_age is not None or not wanted.downloaded_catalog:
                return {"metas": []}
            return {
                "metas": await _downloaded(
                    kind, user, retention, discovery, listings, addresses.of(request), wanted.text_language
                )
            }
        text = extra_of(request).get("search", "").strip() if extra else ""
        if catalog_id != _SEARCH or not text or user.max_age is not None or not wanted.player_search:
            return {"metas": []}
        found = await search_for(user, text, discovery, playback, series=kind == "series")
        return {"metas": [_card(listing, addresses.of(request)) for listing in found]}

    @router.get("/meta/{kind}/{meta_id}.json")
    async def meta(request: Request, api_key: str, kind: Kind, meta_id: str) -> dict[str, dict[str, Any]]:
        user = await accounts.by_api_key(api_key)
        if user.max_age is not None:
            raise Forbidden(NO_AGE_RATING)
        if (parsed := parse_torrent_id(meta_id)) is None:
            raise InvalidRequest("Ismeretlen azonosító.")
        listing = await discovery.listing(parsed[0], parsed[1])
        if not await reaches(user, listing, playback):
            raise Forbidden(NOT_YOUR_TRACKER)
        return {"meta": _page(listing, addresses.of(request))}

    return router


async def _downloaded(
    kind: Kind,
    user: User,
    retention: Retention,
    discovery: Discovery,
    listings: _Listings,
    address: str,
    language: Language,
) -> list[dict[str, Any]]:
    metas: list[dict[str, Any]] = []
    seen_imdb: set[str] = set()
    for kept in await retention.torrents():
        if (
            not kept.tracker_id
            or not kept.torrent_id
            or kept.torrent.size <= 0
            or not user.allows_tracker(kept.tracker_id)
        ):
            continue
        try:
            key = (kept.tracker_id, kept.torrent_id)
            listing = await listings.get(key, partial(discovery.listing, *key))
        except NotFound:
            continue
        if bool(listing.episodes) != (kind == "series"):
            continue
        if listing.imdb_id:
            if listing.imdb_id in seen_imdb:
                continue
            seen_imdb.add(listing.imdb_id)
        metas.append(_downloaded_card(listing, address, kept.torrent.size, kept.torrent.full_size, language))
    return metas


def _downloaded_card(
    listing: Listing, address: str, done: int, total: int, language: Language
) -> dict[str, Any]:
    card = _card(listing, address)
    percent = 100 if total > 0 and done >= total else min(99, max(1, (done * 100) // max(total, 1)))
    status = f"⚡ {Text('Letöltve').to(language)}" if percent == 100 else f"⬇️ {percent}%"
    return card | {
        "id": listing.imdb_id or _id(listing),
        "description": f"{status} | 🧲 {listing.tracker} | 💾 {gibibytes(done, 2)} GiB",
    }


def _id(listing: Listing) -> str:
    return f"hunsource:{listing.tracker_id}:{listing.torrent_id}"


def _card(listing: Listing, address: str) -> dict[str, Any]:
    poster = f"https://images.metahub.space/poster/medium/{listing.imdb_id}/img" if listing.imdb_id else None
    return {
        "id": _id(listing),
        "type": "series" if listing.episodes else "movie",
        "name": listing.name,
        "poster": poster or f"{address}/logo.png",
        "posterShape": "poster" if poster else "square",
        "description": f"🧲 {listing.tracker} | 👥 {listing.seeders} | 💾 {gibibytes(listing.size, 2)} GiB",
    }


def _page(listing: Listing, address: str) -> dict[str, Any]:
    card = _card(listing, address)
    if not listing.episodes:
        return card | {"behaviorHints": {"defaultVideoId": _id(listing)}}
    videos = [
        {
            "id": f"{_id(listing)}:{episode.file.index}",
            "title": episode.file.name,
            "season": episode.season,
            "episode": episode.number,
            "released": f"{episode.aired.isoformat()}T00:00:00.000Z" if episode.aired else _SOME_DAY,
        }
        for episode in listing.episodes
    ]
    return card | {"videos": videos}
