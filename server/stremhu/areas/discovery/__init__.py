"""Discovery: what can be played for a movie or an episode, and from which tracker."""

from stremhu.areas.discovery._model import Credentials, Episode, Findings, MediaRequest, Quality, Source
from stremhu.areas.discovery._service import Discovery

__all__ = ["Credentials", "Discovery", "Episode", "Findings", "MediaRequest", "Quality", "Source"]
