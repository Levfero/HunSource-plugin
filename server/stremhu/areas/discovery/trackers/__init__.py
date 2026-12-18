"""Trackerek. Új tracker felvételéhez elég egy új fájl ebben a mappában."""

import importlib
import pkgutil

from stremhu.areas.discovery.trackers.base import Tracker


def available_trackers() -> dict[str, type[Tracker]]:
    for module in pkgutil.iter_modules(__path__):
        importlib.import_module(f"{__name__}.{module.name}")
    return {tracker.id: tracker for tracker in Tracker.__subclasses__()}
