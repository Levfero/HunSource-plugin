"""Torrents and episodes by their names, for tests that do not download anything."""

from hunsource.areas.engine import Torrent, TorrentFile
from hunsource.areas.metadata import Episode, Media


def torrent(name: str, *paths: str) -> Torrent:
    files = tuple(TorrentFile(i, path, 1000 + i, 0) for i, path in enumerate(paths))
    return Torrent("a", name, 1024, files, data=b"")


def episode(season: int, number: int, *, absolute: int | None = None, **details) -> Media:
    episodes = [Episode(season, number)] + ([Episode(None, absolute)] if absolute else [])
    return Media(("tt1",), ("Cím",), tuple(episodes), **details)
