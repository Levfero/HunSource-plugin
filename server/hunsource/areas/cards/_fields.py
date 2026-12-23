"""What can stand in the template of a card: the fields, what they mean, and their values."""

from collections.abc import Collection
from datetime import UTC, datetime
from pathlib import PurePosixPath

from hunsource.areas.cards._modifiers import LANGUAGES, Value, modify
from hunsource.areas.cards._release import read_release
from hunsource.areas.discovery import parse_numbering
from hunsource.areas.playback import Choice
from hunsource.core.texts import Language, Text

_LANGUAGE_NAMES = {
    "hun": Text("🇭🇺 Magyar"),
    "eng": Text("🇬🇧 Angol"),
    "jpn": Text("🇯🇵 Japán"),
    "kor": Text("🇰🇷 Koreai"),
    "ger": Text("🇩🇪 Német"),
    "fre": Text("🇫🇷 Francia"),
    "spa": Text("🇪🇸 Spanyol"),
    "ita": Text("🇮🇹 Olasz"),
}

# The ones worth offering, in the order of the list on the page. The rest is for templates made elsewhere.
MEANINGS: dict[str, Text] = {
    "stream.resolution": Text("Felbontás"),
    "stream.quality": Text("Forrás"),
    "stream.encode": Text("Kódolás"),
    "stream.visualTags": Text("HDR vagy Dolby Vision"),
    "stream.audioTags": Text("Hang formátuma"),
    "stream.audioChannels": Text("Hangcsatornák"),
    "stream.languages": Text("A hang nyelvei"),
    "stream.flaggedLanguages": Text("A hang nyelvei zászlóval"),
    "stream.languageEmojis": Text("A hang nyelveinek zászlói"),
    "stream.languageCodes": Text("A hang nyelveinek kódjai"),
    "stream.subtitles": Text("A feliratok nyelvei"),
    "stream.subtitleEmojis": Text("A feliratok nyelveinek zászlói"),
    "stream.hungarianSubtitles": Text("Van magyar felirata"),
    "stream.title": Text("Cím"),
    "stream.year": Text("Év"),
    "stream.seasonEpisode": Text("Évad és rész"),
    "stream.seasonPack": Text("Több részes torrent"),
    "stream.filename": Text("A fájl neve"),
    "stream.folderName": Text("A torrent neve"),
    "stream.size": Text("A fájl mérete"),
    "stream.folderSize": Text("A torrent mérete"),
    "stream.seeders": Text("Seederek száma"),
    "stream.trackers": Text("Trackerek"),
    "stream.releaseGroup": Text("Kiadó csapat"),
    "stream.network": Text("Streamingszolgáltató"),
    "stream.editions": Text("Különleges változat"),
    "stream.age": Text("A torrent kora"),
    "service.cached": Text("Letöltve, vagy a TorBoxon megvan"),
    "stream.downloadProgress": Text("Letöltöttség (%)"),
    "stream.lastUsed": Text("Ezt nézted legutóbb"),
    "text.downloaded": Text("A „Letöltve” vagy a „TorBox” szó"),
    "text.lastUsed": Text("A „Legutóbb használt” szöveg"),
    "text.hungarianSubtitles": Text("A „Magyar felirat” szöveg"),
}


def values_of(
    choice: Choice, *, language: Language, favourites: Collection[str], now: datetime | None = None
) -> dict[str, Value]:
    """By the name of the field. `favourites` are the languages of the sound that the user prefers."""
    source = choice.source
    quality = source.quality
    release = read_release(source.file.name, source.torrent_name)
    numbering = parse_numbering(source.file.name)
    of_torrent = parse_numbering(source.torrent_name)
    seasons = [f"S{season:02}" for season in numbering.seasons or of_torrent.seasons if season >= 0]
    episodes = [f"E{episode:02}" for episode in numbering.episodes]
    has_hungarian = bool(source.subtitles) or "hun" in source.embedded_subtitles
    subtitles = [*(["hun"] if has_hungarian else []), *(c for c in source.embedded_subtitles if c != "hun")]
    hours = (
        int(((now or datetime.now(UTC)) - source.created_at).total_seconds() // 3600)
        if source.created_at
        else None
    )
    extension = PurePosixPath(source.file.name).suffix
    media = "series" if episodes else "movie"
    return {
        "stream.resolution": f"{quality.resolution}p" if quality.resolution else None,
        "stream.quality": quality.source,
        "stream.encode": quality.codec,
        "stream.visualTags": [
            *(["DV"] if quality.dolby_vision else ["HDR"] if quality.hdr else []),
            *(["3D"] if quality.is_3d else []),
        ],
        "stream.audioTags": [quality.sound] if quality.sound else [],
        "stream.audioChannels": [quality.channels] if quality.channels else [],
        **_languages(
            "languages", "languageEmojis", "languageCodes", "smallLanguageCodes", quality.audio, language
        ),
        **_languages(
            "subtitles", "subtitleEmojis", "subtitleCodes", "smallSubtitleCodes", subtitles, language
        ),
        **_languages(
            *("uLanguages", "uLanguageEmojis", "uLanguageCodes", "uSmallLanguageCodes"),
            [code for code in quality.audio if code in favourites],
            language,
        ),
        **_languages(
            *("uSubtitles", "uSubtitleEmojis", "uSubtitleCodes", "uSmallSubtitleCodes"),
            [code for code in subtitles if code == "hun"],
            language,
        ),
        "stream.flaggedLanguages": [_flagged(code, language) for code in quality.audio],
        "stream.hungarianSubtitles": has_hungarian,
        "stream.subbed": bool(subtitles),
        "stream.dubbed": None,
        "stream.title": release.title,
        "stream.year": release.year,
        "stream.releaseGroup": release.group,
        "stream.network": release.network,
        "stream.editions": list(release.editions),
        "stream.seasonEpisode": [*seasons[:1], *episodes] if episodes else seasons,
        "stream.seasons": seasons,
        "stream.episodes": episodes,
        "stream.formattedSeasons": _span(seasons),
        "stream.formattedEpisodes": _span(episodes),
        "stream.seasonPack": source.torrent_size > source.file.size
        and bool(episodes)
        and not of_torrent.episodes,
        "stream.filename": source.file.name,
        "stream.folderName": source.torrent_name,
        "stream.size": source.file.size,
        # Not worth showing if there is hardly anything else in the torrent.
        "stream.folderSize": source.torrent_size if source.torrent_size > 1.05 * source.file.size else None,
        "stream.container": extension.removeprefix(".") or None,
        "stream.extension": extension or None,
        "stream.seeders": source.seeders,
        "stream.trackers": list(source.trackers),
        "stream.indexer": ", ".join(source.trackers),
        "stream.private": True,
        "stream.age": None if hours is None else f"{hours // 24}d" if hours >= 24 else f"{max(hours, 0)}h",
        "stream.ageHours": hours,
        # To the player this server is what a debrid service is for other add-ons.
        "stream.type": "debrid",
        "stream.proxied": False,
        "stream.library": choice.downloaded,
        "stream.downloadProgress": f"{choice.downloaded_percent}%" if choice.downloaded_percent else None,
        "stream.lastUsed": choice.last_used,
        "service.cached": choice.downloaded or choice.in_cloud,
        "service.id": "torbox" if choice.in_cloud else "hunsource",
        "service.shortName": "TB" if choice.in_cloud else "HS",
        "service.name": "TorBox" if choice.in_cloud else "HunSource",
        "addon.name": "HunSource",
        "config.addonName": "HunSource",
        "metadata.queryType": media,
        "metadata.type": media,
        "user.languages": [_name(code, language) for code in favourites],
        "text.downloaded": "TorBox" if choice.in_cloud else Text("Letöltve").to(language),
        "text.lastUsed": Text("Legutóbb használt").to(language),
        "text.hungarianSubtitles": Text("Magyar felirat").to(language),
    }


def _languages(
    names: str, flags: str, short: str, small: str, codes: Collection[str], language: Language
) -> dict[str, Value]:
    short_codes: Value = modify(list(codes), "languagecode", [])
    return {
        f"stream.{names}": [_name(code, language) for code in codes],
        f"stream.{flags}": [LANGUAGES[code][0] for code in codes if code in LANGUAGES],
        f"stream.{short}": short_codes,
        f"stream.{small}": modify(short_codes, "smallcaps", []),
    }


def _flagged(code: str, language: Language) -> str:
    return _LANGUAGE_NAMES.get(code, Text(code)).to(language)


def _name(code: str, language: Language) -> str:
    return _flagged(code, language).partition(" ")[2] or code


def _span(numbers: list[str]) -> str | None:
    """E.g. `E01-05` for several ones."""
    return None if not numbers else numbers[0] if len(numbers) == 1 else f"{numbers[0]}-{numbers[-1][1:]}"
