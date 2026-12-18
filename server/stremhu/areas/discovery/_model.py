from dataclasses import dataclass, field

from stremhu.areas.engine import Torrent, TorrentFile


@dataclass(frozen=True, slots=True)
class Episode:
    season: int
    number: int


@dataclass(frozen=True, slots=True)
class MediaRequest:
    imdb_id: str
    episode: Episode | None = None  # none for a movie


@dataclass(frozen=True, slots=True)
class Credentials:
    username: str
    password: str = field(repr=False)


@dataclass(frozen=True, slots=True)
class TrackerHit:
    """A torrent in the tracker's search results, before its .torrent file is downloaded."""

    tracker_id: str
    torrent_id: str
    download_url: str = field(repr=False)  # may contain a key
    imdb_id: str | None
    seeders: int
    hungarian: bool  # according to the tracker's category


@dataclass(frozen=True, slots=True)
class Quality:
    resolution: int | None  # picture height, e.g. 1080
    hdr: bool
    source: str | None  # e.g. BluRay, WEB-DL
    hungarian: bool


@dataclass(frozen=True, slots=True)
class Source:
    """A playable file and where it is available."""

    tracker_id: str
    torrent_id: str
    trackers: tuple[str, ...]  # name of every tracker that has this same file
    torrent: Torrent
    file: TorrentFile
    seeders: int
    quality: Quality


@dataclass(frozen=True, slots=True)
class Findings:
    sources: tuple[Source, ...]
    problems: tuple[str, ...]  # messages for the user, e.g. a tracker that did not respond
