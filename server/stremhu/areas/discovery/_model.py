from dataclasses import dataclass, field

from stremhu.areas.engine import Torrent, TorrentFile


@dataclass(frozen=True, slots=True)
class Episode:
    season: int
    number: int


@dataclass(frozen=True, slots=True)
class MediaRequest:
    imdb_id: str
    episode: Episode | None = None  # filmnél nincs


@dataclass(frozen=True, slots=True)
class Credentials:
    username: str
    password: str = field(repr=False)


@dataclass(frozen=True, slots=True)
class TrackerHit:
    """Egy torrent a tracker találati listájából, a .torrent letöltése előtt."""

    tracker_id: str
    torrent_id: str
    download_url: str = field(repr=False)  # kulcsot tartalmazhat
    imdb_id: str | None
    seeders: int
    hungarian: bool  # a tracker kategóriája szerint


@dataclass(frozen=True, slots=True)
class Quality:
    resolution: int | None  # képmagasság, pl. 1080
    hdr: bool
    source: str | None  # pl. BluRay, WEB-DL
    hungarian: bool


@dataclass(frozen=True, slots=True)
class Source:
    """Egy lejátszható fájl, és hogy honnan érhető el."""

    tracker_id: str
    torrent_id: str
    trackers: tuple[str, ...]  # minden tracker neve, ahol ugyanez a fájl megvan
    torrent: Torrent
    file: TorrentFile
    seeders: int
    quality: Quality


@dataclass(frozen=True, slots=True)
class Findings:
    sources: tuple[Source, ...]
    problems: tuple[str, ...]  # a felhasználónak szóló üzenetek, pl. nem válaszoló tracker
