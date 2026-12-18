"""Discovery: what can be played for a movie or an episode, and from which tracker."""

from hunsource.areas.discovery._model import Credentials, Findings, Quality, Source, Subtitle, TrackerState
from hunsource.areas.discovery._service import Discovery
from hunsource.areas.discovery._subtitles import SUBTITLE_EXTENSIONS, following_episode

__all__ = [
    "SUBTITLE_EXTENSIONS",
    "Credentials",
    "Discovery",
    "Findings",
    "Quality",
    "Source",
    "Subtitle",
    "TrackerState",
    "following_episode",
]
