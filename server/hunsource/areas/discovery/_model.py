from dataclasses import dataclass, field
from datetime import date, datetime

from hunsource.areas.engine import TorrentFile
from hunsource.core.texts import Text


@dataclass(frozen=True, slots=True)
class Query:
    """What to ask from a tracker."""

    text: str
    by_name: bool = False  # otherwise the text is an IMDb identifier


@dataclass(frozen=True, slots=True)
class Credentials:
    username: str
    password: str = field(repr=False)
    totp_secret: str | None = field(default=None, repr=False)  # for two-factor login
    # For when the password is refused, or only a person can log in: the `Cookie` header of the browser that
    # did, and the name of that browser, because sites may tie the session to it.
    cookie: str | None = field(default=None, repr=False)
    user_agent: str | None = None


@dataclass(frozen=True, slots=True)
class TrackerHit:
    """A torrent in the tracker's search results, before its .torrent file is downloaded."""

    tracker_id: str
    torrent_id: str
    download_url: str = field(repr=False)  # may contain a key
    imdb_id: str | None
    seeders: int
    # What the tracker's category says; the resolution is only used if the name has none.
    hungarian: bool
    resolution: int | None
    name: str = ""  # only a hint, because some sites shorten it; empty if it is not known


@dataclass(frozen=True, slots=True)
class Quality:
    resolution: int | None  # picture height, e.g. 1080
    hdr: bool
    source: str | None  # e.g. BluRay, WEB-DL
    audio: tuple[str, ...] = ()  # languages, e.g. "hun"
    codec: str | None = None  # e.g. x265
    sound: str | None = None  # e.g. Atmos
    channels: str | None = None  # e.g. 5.1
    dolby_vision: bool = False
    is_3d: bool = False  # two pictures in one, only good for a 3D screen

    @property
    def hungarian(self) -> bool:
        return "hun" in self.audio


@dataclass(frozen=True, slots=True)
class Subtitle:
    file: TorrentFile
    forced: bool  # only translates signs and foreign speech


@dataclass(frozen=True, slots=True)
class Source:
    """A playable file and where it is available."""

    tracker_id: str
    torrent_id: str
    trackers: tuple[str, ...]  # name of every tracker that has this same file
    info_hash: str
    file: TorrentFile
    seeders: int
    quality: Quality
    subtitles: tuple[Subtitle, ...] = ()  # Hungarian files from the same torrent
    # Languages inside the video, if the tracker or the name tells.
    embedded_subtitles: tuple[str, ...] = ()
    torrent_name: str = ""
    torrent_size: int = 0  # of all of its files
    created_at: datetime | None = None  # the torrent, if its maker has told; with a time zone


@dataclass(frozen=True, slots=True)
class TrackerState:
    """A tracker as the administrator sees it."""

    id: str
    name: str
    has_two_factor: bool
    username: str | None  # none if there is no account
    problem: Text | None  # why the last search failed
    whole_torrents: bool  # downloads everything, not only what is watched
    must_be_whole: bool  # the tracker's rules require it
    heeds_owed: bool  # what has to be seeded is not deleted
    needs_cookie: bool  # instead of a password
    site: str


@dataclass(frozen=True, slots=True)
class ListedEpisode:
    season: int
    number: int
    file: TorrentFile
    aired: date | None = None


@dataclass(frozen=True, slots=True)
class Listing:
    """A torrent that was found by its name, without knowing which movie or series it is."""

    tracker_id: str
    torrent_id: str
    tracker: str
    name: str
    imdb_id: str | None
    seeders: int
    size: int
    episodes: tuple[ListedEpisode, ...]  # empty for a movie
    info_hash: str
    audio: tuple[str, ...]  # languages, as far as the name and the category tell
    created_at: datetime | None

    def contains(self, season: int, episode: int | None) -> bool:
        """Whether it has this episode, or anything from this season."""
        return any(e.season == season and episode in (None, e.number) for e in self.episodes)


@dataclass(frozen=True, slots=True)
class Findings:
    sources: tuple[Source, ...]
    problems: tuple[Text, ...]  # messages for the user, e.g. a tracker that did not respond
