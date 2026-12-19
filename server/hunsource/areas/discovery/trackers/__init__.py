"""Trackers. Adding one takes a single new file in this folder."""

import importlib
import pkgutil
from functools import cache

from hunsource.areas.discovery.trackers.base import Tracker


@cache  # it is asked for every torrent of a list
def available_trackers() -> dict[str, type[Tracker]]:
    for module in pkgutil.iter_modules(__path__):
        importlib.import_module(f"{__name__}.{module.name}")
    return {tracker.id: tracker for tracker in Tracker.__subclasses__()}
