"""Search from the player: the trackers' torrents as movies and series, even if no catalogue knows them."""

import re
from typing import Any, Literal
from urllib.parse import parse_qsl

from fastapi import APIRouter, Request

from hunsource.adapters.address import Addresses
from hunsource.areas.accounts import Accounts
from hunsource.areas.discovery import Discovery, Listing
from hunsource.areas.preferences import PreferenceStore
from hunsource.core.errors import Forbidden, InvalidRequest
from hunsource.core.texts import Text

# `hunsource:<tracker>:<torrent>[:<file>]`. Players may still remember the ones of StremHU Source.
TORRENT_PREFIXES = ["hunsource:", "stremhu-source:"]
_TORRENT = re.compile(
    r"(?:hunsource|stremhu-source):([a-z0-9_-]{1,40}):([\w-]{1,80})(?::(\d{1,6}))?", re.ASCII
)
_SEARCH = "search"
# Players want a date for every episode, but a torrent does not tell it.
_SOME_DAY = "2000-01-01T00:00:00.000Z"

# A torrent found by its name can be anything, so it is not for users with an age limit.
NO_AGE_RATING = Text("Ennek nem ismert a korhatára, ezért nálad nem játszható le.")

type Kind = Literal["movie", "series"]

# Part of the manifest. Players store it, so it does not depend on whether the user has turned search off.
CATALOGS = [
    {"type": kind, "id": _SEARCH, "name": "HunSource", "extra": [{"name": "search", "isRequired": True}]}
    for kind in ("movie", "series")
]


def parse_torrent_id(text: str) -> tuple[str, str, int | None] | None:
    """The tracker, the torrent and the file in one of our own identifiers."""
    if (found := _TORRENT.fullmatch(text)) is None:
        return None
    tracker_id, torrent_id, file_index = found.groups()
    return tracker_id, torrent_id, int(file_index) if file_index else None


def catalog_router(
    accounts: Accounts, preferences: PreferenceStore, discovery: Discovery, addresses: Addresses
) -> APIRouter:
    router = APIRouter(prefix="/api/{api_key}/stremio", include_in_schema=False)

    @router.get("/catalog/{kind}/{catalog_id}.json")
    @router.get("/catalog/{kind}/{catalog_id}/{extra:path}.json")
    async def catalog(
        request: Request, api_key: str, kind: Kind, catalog_id: str, extra: str = ""
    ) -> dict[str, list[dict[str, Any]]]:
        user = await accounts.by_api_key(api_key)
        # The raw address, because an encoded `&` may be part of what was typed.
        raw = request.scope["raw_path"].decode("ascii", "replace").rpartition("/")[2].removesuffix(".json")
        text = dict(parse_qsl(raw)).get("search", "").strip() if extra else ""
        is_allowed = user.max_age is None and (await preferences.of(user.id)).player_search
        if catalog_id != _SEARCH or not text or not is_allowed:
            return {"metas": []}
        found = await discovery.search(text, series=kind == "series")
        return {"metas": [_card(listing, addresses.of(request)) for listing in found]}

    @router.get("/meta/{kind}/{meta_id}.json")
    async def meta(request: Request, api_key: str, kind: Kind, meta_id: str) -> dict[str, dict[str, Any]]:
        if (await accounts.by_api_key(api_key)).max_age is not None:
            raise Forbidden(NO_AGE_RATING)
        if (parsed := parse_torrent_id(meta_id)) is None:
            raise InvalidRequest("Ismeretlen azonosító.")
        listing = await discovery.listing(parsed[0], parsed[1])
        return {"meta": _page(listing, addresses.of(request))}

    return router


def _id(listing: Listing) -> str:
    return f"hunsource:{listing.tracker_id}:{listing.torrent_id}"


def _card(listing: Listing, address: str) -> dict[str, Any]:
    poster = f"https://images.metahub.space/poster/medium/{listing.imdb_id}/img" if listing.imdb_id else None
    return {
        "id": _id(listing),
        "type": "series" if listing.episodes else "movie",
        "name": listing.name,
        "poster": poster or f"{address}/icon.png",
        "posterShape": "poster" if poster else "square",
        "description": f"🧲 {listing.tracker} | 👥 {listing.seeders} | 💾 {listing.size / 1024**3:.2f} GiB",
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
            "released": _SOME_DAY,
        }
        for episode in listing.episodes
    ]
    return card | {"videos": videos}
