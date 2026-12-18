"""Metadata: which movie or episode an identifier means, under every number and title it goes by."""

from hunsource.areas.metadata._model import Entry, Episode, Media, MediaId
from hunsource.areas.metadata._service import Metadata

__all__ = ["Entry", "Episode", "Media", "MediaId", "Metadata"]
