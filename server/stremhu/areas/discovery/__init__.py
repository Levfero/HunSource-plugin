"""Felfedezés: mit lehet lejátszani egy filmhez vagy epizódhoz, és melyik trackerről."""

from stremhu.areas.discovery._model import Credentials, Episode, Findings, MediaRequest, Quality, Source
from stremhu.areas.discovery._service import Discovery

__all__ = ["Credentials", "Discovery", "Episode", "Findings", "MediaRequest", "Quality", "Source"]
