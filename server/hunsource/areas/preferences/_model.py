from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from hunsource.areas.cards import Card
from hunsource.core.texts import Language

type Criterion = Literal[
    "language", "resolution", "source", "picture", "sound", "tracker", "seeders", "cloud"
]
type Picture = Literal["DV", "HDR", "SDR"]
type Resolution = Literal[2160, 1080, 720, 576, 480]


class Preferences(BaseModel):
    """The defaults are what most users of this program want. A new field needs a default as well."""

    model_config = ConfigDict(frozen=True)

    languages: tuple[str, ...] = Field(default=("hun",), max_length=10)  # of the sound, the favourite first
    resolutions: tuple[Resolution, ...] = (
        2160,
        1080,
        720,
        576,
        480,
    )  # the favourite first; the rest is hidden
    # Only used while they are in `order`; the favourite first, and what is missing comes after them.
    sources: tuple[str, ...] = Field(
        default=("Remux", "BluRay", "WEB-DL", "WEBRip", "HDTV", "DVD", "CAM"), max_length=10
    )
    pictures: tuple[Picture, ...] = ("DV", "HDR", "SDR")
    sounds: tuple[str, ...] = Field(
        default=("Atmos", "DTS:X", "TrueHD", "DTS-HD", "FLAC", "DTS", "DD+", "DD", "AAC"), max_length=20
    )
    trackers: tuple[str, ...] = Field(default=(), max_length=20)  # their identifiers
    # What most people have plays the most reliably, so without a choice that comes first.
    order: tuple[Criterion, ...] = Field(default=("seeders", "language", "resolution"), min_length=1)
    hidden_sources: tuple[str, ...] = Field(default=("CAM",), max_length=10)  # e.g. "DVD"
    hidden_codecs: tuple[str, ...] = Field(default=(), max_length=10)  # e.g. "AV1"
    hide_hdr: bool = False
    hide_3d: bool = True
    min_seeders: int = Field(default=0, ge=0, le=1000)
    max_size_gb: int | None = Field(default=None, ge=1, le=1000)
    max_per_resolution: int | None = Field(default=None, ge=1, le=100)  # only the best few
    # Offers the subtitle of another torrent if the watched one has none. That torrent has to be seeded too.
    borrow_subtitles: bool = False
    preload_next: bool = True  # loads the start and subtitles of the next episode from the same pack
    player_search: bool = True  # typing a title in the player also searches the trackers
    downloaded_catalog: bool = False  # shows downloaded and started torrents as a row in the player
    show_storage: bool = True  # shows a storage summary card in the player's stream list
    text_language: Language = "hu"  # of what we write in the player; `languages` is about the sound
    card: Card | None = None  # what a result looks like; none: the way we make it

    @field_validator(
        *("languages", "resolutions", "sources", "pictures", "sounds", "trackers", "order"),
        *("hidden_sources", "hidden_codecs"),
    )
    @classmethod
    def _is_unique[T](cls, values: tuple[T, ...]) -> tuple[T, ...]:
        if len(set(values)) != len(values):
            raise ValueError("ismétlődő érték")
        return values
