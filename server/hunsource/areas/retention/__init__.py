"""Retention: how long to keep and seed what has been watched."""

from hunsource.areas.retention._rules import Policy
from hunsource.areas.retention._service import KeptTorrent, Retention

__all__ = ["KeptTorrent", "Policy", "Retention"]
