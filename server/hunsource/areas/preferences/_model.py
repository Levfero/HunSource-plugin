from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from hunsource.areas.cards import Card
from hunsource.core.texts import Language

type Criterion = Literal["language", "resolution", "seeders"]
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
    order: tuple[Criterion, ...] = Field(default=("language", "resolution", "seeders"), min_length=3)
    hidden_sources: tuple[str, ...] = Field(default=(), max_length=10)  # e.g. "DVD"
    hidden_codecs: tuple[str, ...] = Field(default=(), max_length=10)  # e.g. "AV1"
    hide_hdr: bool = False
    min_seeders: int = Field(default=0, ge=0, le=1000)
    max_size_gb: int | None = Field(default=None, ge=1, le=1000)
    max_per_resolution: int | None = Field(default=None, ge=1, le=100)  # only the best few
    # Offers the subtitle of another torrent if the watched one has none. That torrent has to be seeded too.
    borrow_subtitles: bool = False
    player_search: bool = True  # typing a title in the player also searches the trackers
    text_language: Language = "hu"  # of what we write in the player; `languages` is about the sound
    card: Card | None = None  # what a result looks like; none: the way we make it

    @field_validator("languages", "resolutions", "order", "hidden_sources", "hidden_codecs")
    @classmethod
    def _is_unique[T](cls, values: tuple[T, ...]) -> tuple[T, ...]:
        if len(set(values)) != len(values):
            raise ValueError("ismétlődő érték")
        return values
