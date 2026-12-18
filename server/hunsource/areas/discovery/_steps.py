"""The steps of a search. Each is a pure function that can be tested on its own."""

from collections.abc import Iterable
from dataclasses import replace

from hunsource.areas.discovery._model import MediaRequest, Source, TrackerHit
from hunsource.areas.discovery._names import Numbering, is_video, parse_numbering, parse_quality
from hunsource.areas.engine import Torrent, TorrentFile


def select_file(torrent: Torrent, request: MediaRequest) -> TorrentFile | None:
    """The video inside the torrent that belongs to the requested movie or episode."""
    videos = [file for file in torrent.files if file.size > 0 and is_video(file.name)]
    if request.episode is None:
        return max(videos, key=lambda file: file.size, default=None)
    wanted = request.episode
    matching = [file for file in videos if _file_numbering(torrent, file).matches(wanted)]
    if not matching and len(videos) == 1 and parse_numbering(torrent.name).matches(wanted):
        matching = videos  # a single-episode torrent whose file name says nothing
    return max(matching, key=lambda file: file.size, default=None)


def _file_numbering(torrent: Torrent, file: TorrentFile) -> Numbering:
    """The file's numbering; a missing season comes from the nearest folder, then from the torrent's name."""
    numbering = parse_numbering(file.name)
    if numbering.season is not None:
        return numbering
    folders = reversed(file.path.split("/")[:-1])
    for name in (*folders, torrent.name):
        if (season := parse_numbering(name).season) is not None:
            return replace(numbering, season=season)
    return numbering


def describe(hit: TrackerHit, tracker_name: str, torrent: Torrent, file: TorrentFile) -> Source:
    return Source(
        tracker_id=hit.tracker_id,
        torrent_id=hit.torrent_id,
        trackers=(tracker_name,),
        torrent=torrent,
        file=file,
        seeders=hit.seeders,
        quality=parse_quality(file.name, torrent.name, hungarian=hit.hungarian, resolution=hit.resolution),
    )


def merge_duplicates(sources: Iterable[Source]) -> list[Source]:
    """The same torrent may be on several trackers: it becomes one result with the seeders added up."""
    merged: dict[tuple[str, int], Source] = {}
    for source in sources:
        key = (source.torrent.info_hash, source.file.index)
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
