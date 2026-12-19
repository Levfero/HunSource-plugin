"""The steps of a search. Each is a pure function that can be tested on its own."""

from collections.abc import Iterable
from dataclasses import replace

from hunsource.areas.discovery._model import Source, Subtitle, TrackerHit
from hunsource.areas.discovery._names import names_hungarian_subtitles, parse_quality
from hunsource.areas.discovery._tracks import Tracks
from hunsource.areas.engine import Torrent, TorrentFile


def describe(
    hit: TrackerHit, tracker_name: str, torrent: Torrent, file: TorrentFile, subtitles: tuple[Subtitle, ...]
) -> Source:
    return Source(
        tracker_id=hit.tracker_id,
        torrent_id=hit.torrent_id,
        trackers=(tracker_name,),
        info_hash=torrent.info_hash,
        file=file,
        seeders=hit.seeders,
        quality=parse_quality(file.name, torrent.name, hungarian=hit.hungarian, resolution=hit.resolution),
        subtitles=subtitles,
        embedded_subtitles=("hun",) if names_hungarian_subtitles(file.name, torrent.name) else (),
        torrent_name=torrent.name,
        torrent_size=sum(file.size for file in torrent.files),
        created_at=torrent.created_at,
    )


def apply_tracks(source: Source, tracks: Tracks | None) -> Source:
    """What the details page tells is more reliable than the name and the category."""
    if tracks is None:
        return source
    quality = replace(source.quality, audio=tracks.audio) if tracks.audio else source.quality
    return replace(source, quality=quality, embedded_subtitles=tracks.subtitles or source.embedded_subtitles)


def merge_duplicates(sources: Iterable[Source]) -> list[Source]:
    """The same torrent may be on several trackers: it becomes one result with the seeders added up."""
    merged: dict[tuple[str, int], Source] = {}
    for source in sources:
        key = (source.info_hash, source.file.index)
        if (known := merged.get(key)) is None:
            merged[key] = source
        else:
            merged[key] = replace(
                known, trackers=known.trackers + source.trackers, seeders=known.seeders + source.seeders
            )
    return list(merged.values())


def rank(sources: Iterable[Source]) -> list[Source]:
    """Results without seeders go last; otherwise Hungarian first, then by resolution and seeders."""
    return sorted(
        sources,
        key=lambda source: (
            source.seeders > 0,
            source.quality.hungarian,
            source.quality.resolution or 0,
            source.seeders,
        ),
        reverse=True,
    )
