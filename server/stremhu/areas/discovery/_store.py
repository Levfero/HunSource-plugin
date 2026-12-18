from sqlalchemy.orm import Mapped, mapped_column

from stremhu.core.db import Table


class TrackerAccountRow(Table):
    __tablename__ = "tracker_accounts"

    tracker_id: Mapped[str] = mapped_column(primary_key=True)
    username: Mapped[str]
    password: Mapped[str]


class TorrentFileRow(Table):
    """A letöltött .torrent fájl. A lejátszási linkek erre hivatkoznak, ezért nem járhat le magától."""

    __tablename__ = "torrent_files"

    tracker_id: Mapped[str] = mapped_column(primary_key=True)
    torrent_id: Mapped[str] = mapped_column(primary_key=True)
    data: Mapped[bytes]
