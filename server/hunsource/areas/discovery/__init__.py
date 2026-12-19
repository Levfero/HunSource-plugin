"""Discovery: what can be played for a movie or an episode, and from which tracker."""

from hunsource.areas.discovery._model import (
    Credentials,
    Findings,
    Listing,
    Quality,
    Source,
    Subtitle,
    TrackerState,
)
from hunsource.areas.discovery._numbering import parse_numbering
from hunsource.areas.discovery._service import Discovery
from hunsource.areas.discovery._subtitles import SUBTITLE_EXTENSIONS, following_episode
from hunsource.areas.discovery.trackers import available_trackers

__all__ = [
    "SUBTITLE_EXTENSIONS",
    "Credentials",
    "Discovery",
    "Findings",
    "Listing",
    "Quality",
    "Source",
    "Subtitle",
    "TrackerState",
    "available_trackers",
    "following_episode",
    "parse_numbering",
]
