"""What a user can get: everything from their own trackers, and from the rest only what the cloud has.

The others are searched too, but nothing is ever downloaded from them for this user.
"""

from dataclasses import replace

from hunsource.areas.accounts import User
from hunsource.areas.discovery import Discovery, Findings, Listing
from hunsource.areas.metadata import MediaId
from hunsource.areas.playback import Playback
from hunsource.core.texts import Text

NOT_YOUR_TRACKER = Text("Ez a tracker nálad nem érhető el.")
_NOT_IN_CLOUD = Text(
    "Amit találtam, az most nem játszható le a TorBoxról, a trackere pedig nálad nem érhető el."
)


async def find_for(user: User, media_id: MediaId, discovery: Discovery, playback: Playback) -> Findings:
    if not _reaches_further(user, playback):
        return await discovery.find(media_id, max_age=user.max_age, allowed_trackers=user.allowed_trackers)
    own = Findings((), ())
    if user.may_download:
        own = await discovery.find(media_id, max_age=user.max_age, allowed_trackers=user.allowed_trackers)
    # Not at the same time: what the first search has read does not have to be asked from the trackers again.
    everything = await discovery.find(media_id, max_age=user.max_age)
    have = {source.info_hash for source in own.sources}
    others = replace(
        everything, sources=tuple(source for source in everything.sources if source.info_hash not in have)
    )
    reached = await only_reachable(user, others, playback, tell=not have)
    return replace(reached, sources=own.sources + reached.sources)


async def find_chosen(
    user: User, chosen: tuple[str, str, int | None], discovery: Discovery, playback: Playback
) -> Findings:
    """The torrent that the user has picked by its name."""
    if not user.allows_tracker(chosen[0]) and not playback.may_use_cloud(user):
        return Findings((), (NOT_YOUR_TRACKER,))
    return await only_reachable(user, await discovery.find_listed(*chosen), playback)


async def search_for(
    user: User, text: str, discovery: Discovery, playback: Playback, *, series: bool
) -> list[Listing]:
    own = await discovery.search(text, series=series, allowed_trackers=user.allowed_trackers)
    if not _reaches_further(user, playback):
        return own
    everything = await discovery.search(text, series=series)
    others = [listing for listing in everything if not user.allows_tracker(listing.tracker_id)]
    in_cloud = await playback.in_cloud(user, others)
    return own + [listing for listing in others if listing.info_hash in in_cloud]


async def reaches(user: User, listing: Listing, playback: Playback) -> bool:
    return user.allows_tracker(listing.tracker_id) or bool(await playback.in_cloud(user, [listing]))


async def only_reachable(user: User, found: Findings, playback: Playback, *, tell: bool = True) -> Findings:
    """`tell`: say why nothing is left."""
    if all(user.allows_tracker(source.tracker_id) for source in found.sources):
        return found
    in_cloud = await playback.in_cloud(user, found.sources)
    sources = tuple(
        source
        for source in found.sources
        if user.allows_tracker(source.tracker_id) or source.info_hash in in_cloud
    )
    problems = found.problems if sources or not tell else (*found.problems, _NOT_IN_CLOUD)
    return replace(found, sources=sources, problems=problems)


def _reaches_further(user: User, playback: Playback) -> bool:
    return user.allowed_trackers is not None and playback.may_use_cloud(user)
