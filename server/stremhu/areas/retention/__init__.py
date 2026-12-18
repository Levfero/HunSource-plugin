"""Retention: how long to keep and seed what has been watched."""

from stremhu.areas.retention._rules import Policy
from stremhu.areas.retention._service import Retention

__all__ = ["Policy", "Retention"]
