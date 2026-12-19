"""Puts the results in the user's order. Pure functions that can be tested on their own."""

from collections import Counter
from collections.abc import Iterable, Sequence
from dataclasses import replace

from hunsource.areas.discovery import Findings, Source
from hunsource.areas.playback import Choice
from hunsource.areas.preferences._model import Criterion, Preferences
from hunsource.core.texts import Text


def arrange(findings: Findings, preferences: Preferences) -> Findings:
    """Leaves out what the user does not want to see, and puts the best first."""
    shown = [source for source in findings.sources if _is_wanted(source, preferences)]
    shown.sort(key=lambda source: _rank(source, preferences))
    problems = findings.problems
    if findings.sources and not shown:
        # An empty list would look as if nothing had been found.
        problems += (
            Text("A beállításaid mind a(z) {count} találatot elrejtik.", count=len(findings.sources)),
        )
    return replace(findings, sources=tuple(shown), problems=problems)


def best_few(choices: Sequence[Choice], preferences: Preferences) -> list[Choice]:
    """With a limit, only the first few of each resolution.

    It needs the final order, otherwise what is already downloaded could be left out.
    """
    limit = preferences.max_per_resolution
    seen: Counter[int | None] = Counter()
    chosen: list[Choice] = []
    for choice in choices:
        resolution = choice.source.quality.resolution
        seen[resolution] += 1
        if limit is None or seen[resolution] <= limit:
            chosen.append(choice)
    return chosen


def _is_wanted(source: Source, preferences: Preferences) -> bool:
    quality = source.quality
    return (
        (quality.resolution is None or quality.resolution in preferences.resolutions)
        and quality.source not in preferences.hidden_sources
        and quality.codec not in preferences.hidden_codecs
        and not (quality.hdr and preferences.hide_hdr)
        and not (quality.is_3d and preferences.hide_3d)
        and source.seeders >= preferences.min_seeders
        and (preferences.max_size_gb is None or source.file.size <= preferences.max_size_gb * 1024**3)
    )


def _rank(source: Source, preferences: Preferences) -> tuple[int, ...]:
    """The smaller the better. Without seeders nothing can be played, so those always go last."""
    quality = source.quality
    picture = "DV" if quality.dolby_vision else "HDR" if quality.hdr else "SDR"
    places: dict[Criterion, int] = {
        "language": _place(preferences.languages, quality.audio),
        "resolution": _place(preferences.resolutions, [quality.resolution]),
        "source": _place(preferences.sources, [quality.source]),
        "picture": _place(preferences.pictures, [picture]),
        "sound": _place(preferences.sounds, [quality.sound]),
        "tracker": _place(preferences.trackers, [source.tracker_id]),
        "seeders": -source.seeders,
    }
    return (source.seeders == 0, *(places[criterion] for criterion in preferences.order))


def _place(favourites: Sequence[object], values: Iterable[object]) -> int:
    """The position of the best value among the favourites; after all of them if none is there."""
    return min((favourites.index(value) for value in values if value in favourites), default=len(favourites))
