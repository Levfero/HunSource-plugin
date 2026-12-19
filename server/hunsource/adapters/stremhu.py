"""Takes over the data of StremHU Source: users, tracker accounts and torrents.

Nothing of the old server is changed. The downloaded files are linked, not copied or moved: they appear in
both places, but only take up space once. So one can go back to the old server at any time.
"""

import os
import shutil
import sqlite3
import tempfile
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any

from hunsource.areas.accounts import Accounts
from hunsource.areas.discovery import Credentials, Discovery, available_trackers
from hunsource.areas.engine import Engine, read_torrent
from hunsource.areas.preferences import Preferences, PreferenceStore
from hunsource.areas.retention import Retention
from hunsource.core.clock import utc_now
from hunsource.core.errors import AppError, InvalidRequest, NotFound

_LANGUAGES = {"hun": "hun", "eng": "eng", "jap": "jpn"}
_RESOLUTIONS = {"2160p": 2160, "1080p": 1080, "720p": 720, "576p": 576, "480p": 480}
_SOURCES = {
    **{"remux": "Remux", "bluray": "BluRay", "bdrip": "BluRay", "web-dl": "WEB-DL", "web-rip": "WEBRip"},
    **{"hdtv": "HDTV", "dvd-rip": "DVD", "cam": "CAM"},
}
_PICTURES = {"dolby-vision": "DV", "hdr10p": "HDR", "hdr10": "HDR", "hlg": "HDR", "sdr": "SDR"}
_SOUNDS = {
    **{"dolby-atmos": "Atmos", "dts-x": "DTS:X", "truehd": "TrueHD", "dts-hd-ma": "DTS-HD", "flac": "FLAC"},
    **{"dts": "DTS", "eac3": "DD+", "ac3": "DD", "aac": "AAC"},
}
# The old categories that decide the order, and what they are called here.
_CRITERIA = {
    **{"language": "language", "resolution": "resolution", "source": "source", "site": "tracker"},
    **{"video-quality": "picture", "audio-quality": "sound", "audio-spatial": "sound"},
}


@dataclass(slots=True)
class Report:
    users: int = 0
    trackers: int = 0
    torrents: int = 0
    problems: tuple[str, ...] = ()


class OldServer:
    """The data folder of StremHU Source, the one that was mounted to `/app/data`."""

    def __init__(self, folder: Path) -> None:
        self._folder = folder
        self._database = folder / "system" / "database" / "app.db"
        if not self._database.is_file():
            raise NotFound("Itt nincs StremHU Source adatbázis: {file}", file=self._database)

    @property
    def downloads(self) -> Path:
        return self._folder / "downloads"

    def check_writable(self) -> None:
        try:
            with tempfile.TemporaryFile(dir=self.downloads if self.downloads.is_dir() else self._folder):
                pass
        except OSError:
            raise InvalidRequest(
                "A régi adatmappa nem írható. Dockerben a --user root kapcsolóval futtasd ezt a parancsot."
            ) from None

    def signing_key(self) -> str | None:
        """None if it was given in an environment variable instead of being generated."""
        file = self._folder / "system" / "session_secret"
        return file.read_text(encoding="utf-8").strip() if file.is_file() else None

    def rows(self, query: str, *values: object) -> list[dict[str, Any]]:
        """Every column by its name: the versions of the old server do not have the same ones."""
        database = sqlite3.connect(f"{self._database.resolve().as_uri()}?mode=ro", uri=True)
        try:
            database.row_factory = sqlite3.Row
            return [dict(row) for row in database.execute(query, values)]
        except sqlite3.Error as error:
            raise InvalidRequest("A régi adatbázis nem olvasható: {error}", error=error) from None
        finally:
            database.close()

    def preferences(self, user: dict[str, Any]) -> Preferences:
        """What has a counterpart here. The choices of the administrator count where the user made none."""
        chosen = self._choices(
            'SELECT definition_id, "order" FROM user_preference_definitions WHERE user_id = ?', user["id"]
        ) or self._choices('SELECT definition_id, "order" FROM system_preference_definitions')
        query = "SELECT attribute_id FROM attribute_exclusions WHERE user_id = ? OR user_id IS NULL"
        excluded = {row["attribute_id"] for row in self.rows(query, user["id"])}
        criteria = list(dict.fromkeys(_CRITERIA[name] for name in chosen if name in _CRITERIA))
        sounds = [*chosen.get("audio-spatial", ()), *chosen.get("audio-quality", ())]
        favourites = {
            "trackers": [name for name in chosen.get("site", ()) if name in available_trackers()],
            "sources": _known(chosen.get("source", ()), _SOURCES),
            "pictures": _known(chosen.get("video-quality", ()), _PICTURES),
            "sounds": _known(sounds, _SOUNDS),
        }
        if criteria:
            missing = [name for name in ("language", "resolution") if name not in criteria]
            favourites["order"] = [*criteria, *missing, "seeders"]
        resolutions = _known(chosen.get("resolution", ()), _RESOLUTIONS)
        resolutions += [value for value in _RESOLUTIONS.values() if value not in resolutions]
        hidden = _known(excluded, _RESOLUTIONS)
        return Preferences.model_validate(
            {
                "languages": _known(chosen.get("language", ()), _LANGUAGES) or ["hun"],
                "resolutions": [value for value in resolutions if value not in hidden],
                "hidden_sources": sorted(_known(excluded, _SOURCES)),
                "hide_hdr": "hdr10" in excluded,
                "hide_3d": "3d" in excluded,
                "min_seeders": min(max(user.get("torrent_seed") or 0, 0), 1000),
                "player_search": bool(user.get("enable_catalog_search", True)),
                "borrow_subtitles": bool(user.get("enable_fallback_subtitles")),
                **{name: values for name, values in favourites.items() if values},
            }
        )

    def _choices(self, query: str, *values: object) -> dict[str, list[str]]:
        """By category, the most important first: the chosen values, the best first."""
        found: dict[str, list[str]] = {}
        for row in self.rows(f'{query} ORDER BY "order"', *values):
            attributes = self.rows(
                "SELECT preference_id, attribute_id FROM preference_definitions "
                "JOIN preference_definition_attributes ON definition_id = preference_definitions.id "
                'WHERE preference_definitions.id = ? ORDER BY preference_definition_attributes."order"',
                row["definition_id"],
            )
            for attribute in attributes:
                found.setdefault(attribute["preference_id"], []).append(attribute["attribute_id"])
        return found


async def take_over(
    old: OldServer,
    accounts: Accounts,
    preferences: PreferenceStore,
    discovery: Discovery,
    engine: Engine,
    retention: Retention,
) -> Report:
    """Fills an empty server. Call it while the server is not running."""
    if await accounts.all():
        raise InvalidRequest("Csak üres szerverre lehet átköltözni, ezen már van felhasználó.")
    old.check_writable()
    report, problems, kinds = Report(), list[str](), available_trackers()
    for account in old.rows("SELECT * FROM indexer_accounts"):
        if account["indexer_id"] not in kinds:
            problems.append(f"Ismeretlen tracker: {account['indexer_id']}")
            continue
        secret = account.get("totp_secret") or None
        credentials = Credentials(account["username"], account["password"], secret)
        whole = True if account.get("download_full_torrent") else None
        await discovery.save_account(account["indexer_id"], credentials, whole_torrents=whole)
        report.trackers += 1
    # Links that players have stored need the .torrent files, even if nothing is downloaded from them.
    for row in old.rows("SELECT indexer_id, torrent_id, torrent_bytes FROM torrent_files"):
        try:
            await discovery.save_torrent(row["indexer_id"], row["torrent_id"], row["torrent_bytes"])
        except InvalidRequest:
            problems.append(f"Hibás .torrent fájl: {row['indexer_id']}/{row['torrent_id']}")
    for row in old.rows(
        "SELECT torrents.*, torrent_bytes, last_used_at FROM torrents "
        "JOIN torrent_files USING (indexer_id, torrent_id)"
    ):
        try:
            torrent = read_torrent(row["torrent_bytes"])
            whole = row["full_download"]
            if whole is None:
                whole = kinds[row["indexer_id"]].needs_whole_torrent
            engine.adopt(torrent, row["resume_bytes"], old.downloads, whole=bool(whole))
        except (AppError, KeyError) as error:
            problems.append(f"{row['indexer_id']}/{row['torrent_id']}: {error}")
            continue
        source = (torrent.info_hash, row["indexer_id"], row["torrent_id"])
        await retention.watched(*source, at=_time(row["last_used_at"]))
        if row["is_persisted"]:
            await retention.keep(torrent.info_hash, is_kept=True)
        report.torrents += 1
    # The users come last: a server with users is not empty, so until then all this can be repeated.
    for user in old.rows("SELECT * FROM users"):
        created = await accounts.create(
            user["username"], api_key=user["api_key"], is_admin=user["role_id"] == "admin"
        )
        await preferences.save(created.id, old.preferences(user))
        report.users += 1
    report.problems = tuple(problems)
    return report


def forget(old: OldServer) -> None:
    """Deletes what only the old server needs. After this there is no way back."""
    old.check_writable()
    query = "SELECT torrent_bytes FROM torrents JOIN torrent_files USING (indexer_id, torrent_id)"
    for row in old.rows(query):
        # The links in our own folders are different names for the same data, so they are not affected.
        name = read_torrent(row["torrent_bytes"]).files[0].path.partition("/")[0]
        path = old.downloads / name
        if path.is_dir():
            shutil.rmtree(path)
        else:
            path.unlink(missing_ok=True)
    shutil.rmtree(old.downloads.parent / "system")


def give_to_user(folder: Path, user_id: int) -> None:
    """The old server ran as root, this one does not. Only does something if it is started as root."""
    if not hasattr(os, "geteuid") or os.geteuid() != 0:
        return
    for path in (folder, *folder.rglob("*")):
        os.chown(path, user_id, user_id)


def _known[T](names: Iterable[str], meanings: dict[str, T]) -> list[T]:
    return list(dict.fromkeys(meanings[name] for name in names if name in meanings))


def _time(value: str | None) -> datetime:
    try:
        return min(datetime.fromisoformat(value or "").replace(tzinfo=None), utc_now())
    except ValueError:
        return utc_now()
