"""How much of the disk counts against the storage limit of a user."""

from collections.abc import Callable

from hunsource.areas.engine import Engine, StoredTorrent


class Quota:
    """What is left of a user's storage limit, with the disk as it was when this object was made.

    Looking at the disk takes long with hundreds of torrents, so a whole list of results shares one.
    """

    def __init__(self, left: int, engine: Engine, needs_whole: Callable[[str, str], bool]) -> None:
        """`needs_whole` tells about a torrent and its tracker whether everything has to be downloaded."""
        self._left = left
        self._engine = engine
        self._needs_whole = needs_whole
        self._stored = {torrent.info_hash: torrent for torrent in engine.torrents()}

    def fits(
        self, info_hash: str, tracker_id: str, file_index: int, file_size: int, torrent_size: int
    ) -> bool:
        """Whether playing this file stays within the limit."""
        needed = self._needed(info_hash, tracker_id, file_index, file_size, torrent_size)
        return needed == 0 or needed <= self._left

    def _needed(
        self, info_hash: str, tracker_id: str, file_index: int, file_size: int, torrent_size: int
    ) -> int:
        """How many extra bytes starting this playback would take."""
        if self._engine.has_file(info_hash, file_index, file_size):
            return 0
        if (stored := self._stored.get(info_hash)) is not None:
            if stored.is_whole:
                return 0
            return max(0, file_size - self._engine.file_done(info_hash, file_index))
        return torrent_size if self._needs_whole(info_hash, tracker_id) else file_size


def counted_bytes(torrent: StoredTorrent) -> int:
    """Whole-download torrents reserve their full size; partial ones count what is on the disk."""
    return torrent.full_size if torrent.is_whole else torrent.size
