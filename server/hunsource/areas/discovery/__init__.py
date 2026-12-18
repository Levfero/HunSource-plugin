"""Discovery: what can be played for a movie or an episode, and from which tracker."""

from hunsource.areas.discovery._model import Credentials, Episode, Findings, MediaRequest, Quality, Source
from hunsource.areas.discovery._service import Discovery
from hunsource.areas.discovery.trackers import available_trackers

__all__ = [
    "Credentials",
    "Discovery",
    "Episode",
    "Findings",
    "MediaRequest",
    "Quality",
    "Source",
    "available_trackers",
]
