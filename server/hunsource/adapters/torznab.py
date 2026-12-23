"""Torznab: lets Prowlarr, Sonarr and Radarr search the trackers through this server.

Its errors are XML documents with a number of their own, and the HTTP status is always 200.
"""

import re
from collections.abc import Collection
from datetime import UTC, datetime
from email.utils import format_datetime
from urllib.parse import quote
from xml.etree import ElementTree as ET

from fastapi import APIRouter, Request, Response

from hunsource.adapters.address import Addresses
from hunsource.adapters.results import NOT_YOUR_TRACKER
from hunsource.areas.accounts import Accounts
from hunsource.areas.discovery import Discovery, Listing
from hunsource.areas.metadata import MediaId
from hunsource.core.errors import AppError, Forbidden, NotAllowed

_ATOM = "http://www.w3.org/2005/Atom"
_TORZNAB = "http://torznab.com/schemas/2015/feed"
_NEWZNAB = "http://www.newznab.com/DTD/2010/feeds/attributes/"
for _prefix, _namespace in (("atom", _ATOM), ("torznab", _TORZNAB), ("newznab", _NEWZNAB)):
    ET.register_namespace(_prefix, _namespace)

_MOVIES, _SERIES = 2000, 5000
_CATEGORIES = {
    (_MOVIES, "Movies"): {2010: "Foreign", 2030: "SD", 2040: "HD", 2045: "UHD"},
    (_SERIES, "TV"): {5020: "Foreign", 5030: "SD", 5040: "HD", 5045: "UHD"},
}
# What can be searched for, under the names of the protocol.
_FUNCTIONS = {
    "search": ("search", "q,imdbid,tmdbid"),
    "tvsearch": ("tv-search", "q,imdbid,tvdbid,tmdbid,season,ep"),
    "movie": ("movie-search", "q,imdbid,tmdbid"),
}
_LANGUAGES = {"hun": "Hungarian", "eng": "English", "jpn": "Japanese"}
_MAX_LIMIT, _USUAL_LIMIT = 200, 100
_WRONG_KEY, _NOT_FOR_YOU, _MISSING, _WRONG, _NO_SUCH_FUNCTION, _FAILED = 100, 102, 200, 201, 202, 900
# XML cannot contain these at all, not even escaped.
_FORBIDDEN = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\ufffe\uffff]")


class _ProtocolError(Exception):
    def __init__(self, code: int, text: str) -> None:
        super().__init__(text)
        self.code = code


def torznab_router(accounts: Accounts, discovery: Discovery, addresses: Addresses) -> APIRouter:
    router = APIRouter(prefix="/api", include_in_schema=False)

    # Some programs always add `/api` to the address.
    @router.get("/torznab")
    @router.get("/torznab/api")
    async def torznab(request: Request) -> Response:
        # The names of the parameters may be written in any case.
        asked = {name.lower(): value.strip() for name, value in request.query_params.items() if value.strip()}
        try:
            user = await accounts.by_api_key(asked.get("apikey", ""))
            if asked.get("t") == "caps":
                return _xml(_capabilities())
            if user.max_age is not None:  # the program would get everything
                raise _ProtocolError(_NOT_FOR_YOU, "Not available with an age limit")
            found = await _search(discovery, asked, allowed_trackers=user.allowed_trackers)
            address = addresses.of(request)
            return _xml(
                _feed(found, asked, f"{address}/api/torznab", f"{address}/api/{user.api_key}/torrent")
            )
        except NotAllowed:
            return _xml(ET.Element("error", code=str(_WRONG_KEY), description="Incorrect user credentials"))
        except _ProtocolError as error:
            return _xml(ET.Element("error", code=str(error.code), description=str(error)))
        except AppError as error:
            return _xml(ET.Element("error", code=str(_FAILED), description=str(error)))

    @router.get("/{api_key}/torrent/{tracker_id}/{torrent_id}.torrent")
    async def torrent_file(api_key: str, tracker_id: str, torrent_id: str) -> Response:
        """For the user's own torrent client: it downloads and seeds under the user's tracker account."""
        user = await accounts.by_api_key(api_key)
        if user.max_age is not None:
            raise Forbidden("Korhatárral ez nem érhető el.")
        if not user.allows_tracker(tracker_id):
            raise Forbidden(NOT_YOUR_TRACKER)
        data = await discovery.torrent_file(tracker_id, torrent_id)
        return Response(data, media_type="application/x-bittorrent", headers={"Cache-Control": "no-store"})

    return router


async def _search(
    discovery: Discovery, asked: dict[str, str], *, allowed_trackers: Collection[str] | None = None
) -> list[Listing]:
    function = asked.get("t")
    if function is None:
        raise _ProtocolError(_MISSING, "Missing parameter (t)")
    if function not in _FUNCTIONS:
        raise _ProtocolError(_NO_SUCH_FUNCTION, f"No such function ({function})")
    season, episode = _number(asked, "season", r"[sS]?(\d{1,4})"), None
    if "/" in asked.get("ep", ""):
        return []  # `ep=05/13` asks for the episode of a day; the trackers do not know those
    episode = _number(asked, "ep", r"[eE]?(\d{1,5})")
    if episode is not None and season is None:
        raise _ProtocolError(_MISSING, "Missing parameter (season)")
    if media_id := _media_id(asked, is_series=function == "tvsearch" or season is not None):
        found = await discovery.releases(
            media_id, season=season, episode=episode, allowed_trackers=allowed_trackers
        )
    elif text := asked.get("q"):
        wanted = [False] if function == "movie" else [True] if function == "tvsearch" else [False, True]
        found = [
            listing
            for series in wanted
            for listing in await discovery.search(text, series=series, allowed_trackers=allowed_trackers)
        ]
        if season is not None:
            found = [listing for listing in found if listing.contains(season, episode)]
    else:
        return []  # the newest ones, for a program that checks regularly; the trackers have no such list here
    return sorted(found, key=lambda listing: listing.seeders, reverse=True)


def _media_id(asked: dict[str, str], *, is_series: bool) -> MediaId | None:
    numbers = (1, 1) if is_series else (None, None)  # only tells that it is a series
    if imdb := asked.get("imdbid"):
        digits = imdb.lower().removeprefix("tt")
        if not re.fullmatch(r"\d{7,10}", digits):
            raise _ProtocolError(_WRONG, "Incorrect parameter (imdbid)")
        return MediaId("imdb", f"tt{digits}", *numbers)
    if (tvdb := _number(asked, "tvdbid", r"(\d{1,10})")) is not None:
        return MediaId("tvdb", str(tvdb), *numbers)
    if (tmdb := _number(asked, "tmdbid", r"(\d{1,10})")) is not None:
        return MediaId("tmdb", str(tmdb), *numbers)
    return None


def _number(asked: dict[str, str], name: str, pattern: str) -> int | None:
    if name not in asked:
        return None
    if (found := re.fullmatch(pattern, asked[name], re.ASCII)) is None:
        raise _ProtocolError(_WRONG, f"Incorrect parameter ({name})")
    return int(found[1])


def _capabilities() -> ET.Element:
    root = ET.Element("caps")
    ET.SubElement(root, "server", version="1.3", title="HunSource")
    ET.SubElement(root, "limits", max=str(_MAX_LIMIT), default=str(_USUAL_LIMIT))
    searching = ET.SubElement(root, "searching")
    for name, parameters in _FUNCTIONS.values():
        ET.SubElement(searching, name, available="yes", supportedParams=parameters)
    categories = ET.SubElement(root, "categories")
    for (number, name), parts in _CATEGORIES.items():
        category = ET.SubElement(categories, "category", id=str(number), name=name)
        for part, part_name in parts.items():
            ET.SubElement(category, "subcat", id=str(part), name=part_name)
    return root


def _feed(found: list[Listing], asked: dict[str, str], address: str, torrents: str) -> ET.Element:
    offset = _number(asked, "offset", r"(\d{1,9})") or 0
    limit = _number(asked, "limit", r"(\d{1,9})")
    limit = _USUAL_LIMIT if limit is None else min(limit, _MAX_LIMIT)
    root = ET.Element("rss", version="2.0")
    channel = ET.SubElement(root, "channel")
    ET.SubElement(channel, f"{{{_ATOM}}}link", href=address, rel="self", type="application/rss+xml")
    for name, text in (("title", "HunSource"), ("description", "HunSource"), ("link", address)):
        ET.SubElement(channel, name).text = text
    ET.SubElement(channel, f"{{{_NEWZNAB}}}response", offset=str(offset), total=str(len(found)))
    for listing in found[offset : offset + limit]:
        channel.append(_item(listing, torrents))
    return root


def _item(listing: Listing, torrents: str) -> ET.Element:
    category = str(_SERIES if listing.episodes else _MOVIES)
    url = f"{torrents}/{listing.tracker_id}/{quote(listing.torrent_id, safe='')}.torrent"
    item = ET.Element("item")
    for name, text in (
        ("title", _FORBIDDEN.sub("", listing.name)),
        ("pubDate", format_datetime(listing.created_at or datetime(2000, 1, 1, tzinfo=UTC))),
        ("size", str(listing.size)),
        ("link", url),
        ("category", category),
        ("type", "private"),
    ):
        ET.SubElement(item, name).text = text
    ET.SubElement(item, "guid", isPermaLink="false").text = f"{listing.tracker_id}:{listing.torrent_id}"
    ET.SubElement(item, "jackettindexer", id=listing.tracker_id).text = listing.tracker
    ET.SubElement(item, "enclosure", url=url, length=str(listing.size), type="application/x-bittorrent")
    attributes = [
        ("category", category),
        ("size", str(listing.size)),
        ("seeders", str(listing.seeders)),
        ("infohash", listing.info_hash),
        *((("imdbid", listing.imdb_id), ("imdb", listing.imdb_id[2:])) if listing.imdb_id else ()),
        *(("language", _LANGUAGES[code]) for code in listing.audio if code in _LANGUAGES),
    ]
    for name, value in attributes:
        ET.SubElement(item, f"{{{_TORZNAB}}}attr", name=name, value=value)
    return item


def _xml(root: ET.Element) -> Response:
    content = ET.tostring(root, encoding="utf-8", xml_declaration=True)
    kind = "application/rss+xml" if root.tag == "rss" else "application/xml"
    return Response(content, media_type=f"{kind}; charset=utf-8", headers={"Cache-Control": "no-store"})
