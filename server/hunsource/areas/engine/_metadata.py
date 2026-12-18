"""The contents of a .torrent file, without libtorrent types."""

from dataclasses import dataclass, field
from pathlib import PurePosixPath

import libtorrent as lt

from hunsource.core.errors import InvalidRequest


@dataclass(frozen=True, slots=True)
class TorrentFile:
    index: int
    path: str
    size: int
    offset: int  # where the file starts in the torrent's concatenated contents

    @property
    def name(self) -> str:
        return PurePosixPath(self.path).name


@dataclass(frozen=True, slots=True)
class Torrent:
    info_hash: str
    name: str
    piece_size: int
    files: tuple[TorrentFile, ...]
    data: bytes = field(repr=False)  # the whole .torrent file; needed to start the download


def read_torrent(data: bytes) -> Torrent:
    try:
        info = lt.torrent_info(data)
    except RuntimeError as error:
        raise InvalidRequest("A letöltött .torrent fájl hibás.") from error
    layout = info.layout()
    return Torrent(
        info_hash=str(info.info_hash()),
        name=info.name(),
        piece_size=info.piece_length(),
        files=tuple(
            TorrentFile(
                index=index,
                path=layout.file_path(index).replace("\\", "/"),
                size=layout.file_size(index),
                offset=layout.file_offset(index),
            )
            for index in range(layout.num_files())
        ),
        data=data,
    )
