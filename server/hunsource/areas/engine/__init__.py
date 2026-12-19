"""Torrent engine: downloading, reading while downloading, seeding. Only this area knows libtorrent."""

from hunsource.areas.engine._engine import Engine, StoredTorrent, TorrentDetails
from hunsource.areas.engine._metadata import Torrent, TorrentFile, read_torrent
from hunsource.areas.engine._settings import Connection, Direct, Limits, Network, Proxy

__all__ = [
    "Connection",
    "Direct",
    "Engine",
    "Limits",
    "Network",
    "Proxy",
    "StoredTorrent",
    "Torrent",
    "TorrentDetails",
    "TorrentFile",
    "read_torrent",
]
