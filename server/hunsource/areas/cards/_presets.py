"""The cards that can be chosen on the page without writing a template."""

from dataclasses import dataclass

from pydantic import BaseModel, ConfigDict, Field

from hunsource.core.texts import Text


class Card(BaseModel):
    """Two templates, see `_language.py`. The files that AIOStreams exports have the same shape."""

    model_config = ConfigDict(frozen=True)

    name: str = Field(max_length=10_000)
    description: str = Field(max_length=10_000)


@dataclass(frozen=True, slots=True)
class Preset:
    id: str
    label: Text
    card: Card


_BOX_RESOLUTION = (
    "{stream.resolution::replace('2160p','🔥 4K')::replace('1080p','💎 Full HD')"
    "::replace('720p','💿 HD')::replace('576p','📼 SD')::replace('480p','📼 SD')::default('❓ ?')}"
)

_RESOLUTION_BADGE = (
    "{stream.resolution::replace('2160p','🟣 4K')::replace('1080p','🔵 Full HD')"
    "::replace('720p','🟢 HD')::replace('576p','🟡 SD')::replace('480p','🟡 SD')::default('⚪ ?')}"
)

_CINEMA_RESOLUTION = (
    "{stream.resolution::replace('2160p','🎬 4K')::replace('1080p','🎬 Full HD')"
    "::replace('720p','🎬 HD')::replace('576p','🎬 SD')::replace('480p','🎬 SD')::default('🎬 ?')}"
)

_CLASSIC_STATE = (
    """{service.cached[" | ⚡ {text.downloaded}"||"""
    """"{stream.downloadProgress::exists[" | ⬇️ {stream.downloadProgress}"""
    """{stream.lastUsed[" · 🕒 {text.lastUsed}"||""]}"||"""
    """"{stream.lastUsed[" | 🕒 {text.lastUsed}"||""]}"]}"]}"""
)

# The first one is the default.
PRESETS = (
    Preset(
        "default",
        Text("Alap"),
        Card(
            name="╭────────────────────\n│ " + _BOX_RESOLUTION + """{? · {stream.visualTags::join(' ')}?}"""
            """{service.cached[" · ⚡ {text.downloaded}"||"{? · ⬇️ {stream.downloadProgress}?}"]}
{stream.lastUsed["├────────────────────"||""]}
{stream.lastUsed["│ ⭐ 🕒 {text.lastUsed}"||""]}
╰────────────────────""",
            description="""🎬 {stream.title}{? ({stream.year})?}{? · {stream.seasonEpisode::join('')}?}
{?🎥 {stream.quality}?}{? · {stream.encode}?}{? · {stream.network}?}{? · {stream.editions::join(', ')}?}
{?🔊 {stream.flaggedLanguages::join(', ')}?}{? · {stream.audioTags::join(' ')}?}{? {stream.audioChannels::join(' ')}?}
{?💬 {stream.subtitles::join(', ')}?}
💾 {stream.size::sbytes2}{stream.seasonPack[" / {stream.folderSize::sbytes2}"||""]} · 👥 {stream.seeders}{? · 📅 {stream.age}?}
🧲 {stream.trackers::join(', ')}{? · 🏷️ {stream.releaseGroup}?}""",
        ),
    ),
    Preset(
        "short",
        Text("Tömör"),
        Card(
            name=_RESOLUTION_BADGE + """{? {stream.visualTags::join(' ')}?}"""
            """{service.cached[" ⚡"||"{? ⬇️ {stream.downloadProgress}?}{stream.lastUsed[" 🕒"||""]}"]}""",
            description="""{?{stream.languageEmojis::join(' ')} · ?}{stream.hungarianSubtitles["💬 · "||""]}"""
            """{stream.size::sbytes2} · 👥 {stream.seeders} · {stream.trackers::join(', ')}""",
        ),
    ),
    Preset(
        "classic",
        Text("Klasszikus"),
        Card(
            name="""{stream.resolution::default('?')}{? | {stream.visualTags::join(' ')}?}"""
            + _CLASSIC_STATE,
            description="""🧲 {stream.trackers::join(', ')} | 👥 {stream.seeders} | 💾 {stream.size::sbytes2}
{?{stream.flaggedLanguages::join(', ')}?}"""
            """{stream.hungarianSubtitles[" | 💬 {text.hungarianSubtitles}"||""]}"""
            """{? | {stream.quality}?}{? | {stream.encode}?}"""
            """{? | {stream.audioTags::join(' ')}?}{? {stream.audioChannels::join(' ')}?}
📁 {stream.filename}""",
        ),
    ),
    Preset(
        "cinema",
        Text("Mozi"),
        Card(
            name=_CINEMA_RESOLUTION + """{? · {stream.visualTags::join(' ')}?}
{service.cached["⚡ {text.downloaded}"||"{?⬇️ {stream.downloadProgress}?}"]}"""
            """{stream.lastUsed["{service.cached[" · "||"{stream.downloadProgress::exists[" · "||""]}"]}⭐ {text.lastUsed}"||""]}""",
            description="""{?🔊 {stream.flaggedLanguages::join(' · ')}?}"""
            """{stream.hungarianSubtitles[" · 💬 {text.hungarianSubtitles}"||""]}
{?🎞️ {stream.quality}?}{? · {stream.encode}?}{? · 🎧 {stream.audioTags::join(' ')}?}{? {stream.audioChannels::join(' ')}?}
💾 {stream.size::sbytes2} · 👥 {stream.seeders} · 🧲 {stream.trackers::join(', ')}""",
        ),
    ),
)
