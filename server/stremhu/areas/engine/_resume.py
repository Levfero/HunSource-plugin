"""A torrentek mentett állapota: ebből folytatódik a seedelés és a letöltés újraindítás után."""

import logging
from collections.abc import Iterator
from pathlib import Path

logger = logging.getLogger(__name__)


class ResumeFiles:
    """Torrentenként egy fájl, benne a teljes .torrent tartalommal, a trackerekkel és a meglévő darabokkal."""

    def __init__(self, folder: Path) -> None:
        self._folder = folder

    def load_all(self) -> Iterator[tuple[str, bytes]]:
        self._folder.mkdir(parents=True, exist_ok=True)
        for path in sorted(self._folder.glob("*.resume")):
            yield path.stem, path.read_bytes()

    def save(self, info_hash: str, data: bytes) -> None:
        # Előbb külön fájlba: áramszünet után se maradhasson félig írt állapot.
        unfinished = self._path(info_hash).with_suffix(".tmp")
        unfinished.write_bytes(data)
        unfinished.replace(self._path(info_hash))

    def delete(self, info_hash: str) -> None:
        self._path(info_hash).unlink(missing_ok=True)

    def _path(self, info_hash: str) -> Path:
        return self._folder / f"{info_hash}.resume"
