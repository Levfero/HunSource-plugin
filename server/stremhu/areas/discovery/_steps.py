"""A keresés lépései. Mindegyik tiszta függvény: listát kap, újat ad vissza, és külön tesztelhető."""

from collections.abc import Iterable
from dataclasses import replace

from stremhu.areas.discovery._model import MediaRequest, Source, TrackerHit
from stremhu.areas.discovery._names import Numbering, is_video, parse_numbering, parse_quality
from stremhu.areas.engine import Torrent, TorrentFile


def select_file(torrent: Torrent, request: MediaRequest) -> TorrentFile | None:
    """A kért filmhez vagy epizódhoz tartozó videó a torrenten belül."""
    videos = [file for file in torrent.files if file.size > 0 and is_video(file.name)]
    if request.episode is None:
        return max(videos, key=lambda file: file.size, default=None)
    wanted = request.episode
    matching = [file for file in videos if _file_numbering(torrent, file).matches(wanted)]
    if not matching and len(videos) == 1 and parse_numbering(torrent.name).matches(wanted):
        matching = videos  # egyepizódos torrent semmitmondó fájlnévvel
    return max(matching, key=lambda file: file.size, default=None)


def _file_numbering(torrent: Torrent, file: TorrentFile) -> Numbering:
    """A fájl számozása; a hiányzó évadot a legközelebbi mappa, végül a torrent neve adja meg."""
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
        quality=parse_quality(file.name, torrent.name, hungarian=hit.hungarian),
    )


def merge_duplicates(sources: Iterable[Source]) -> list[Source]:
    """Ugyanaz a torrent több trackeren is fent lehet: egy találat lesz belőle, összeadott seederekkel."""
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
    """Seeder nélküli a végére; azon belül magyar elöl, majd felbontás és seederszám szerint."""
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
