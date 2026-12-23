"""Made-up results, to show what a card looks like."""

from datetime import UTC, datetime, timedelta

from hunsource.areas.discovery import Quality, Source
from hunsource.areas.engine import TorrentFile
from hunsource.areas.playback import Choice
from hunsource.core.sizes import GIB

NOW = datetime(2026, 1, 31, tzinfo=UTC)


def _sample(
    name: str,
    gib: float,
    quality: Quality,
    *trackers: str,
    seeders: int,
    folder: str | None = None,
    total_gib: float | None = None,
    subtitles: tuple[str, ...] = (),
    days: int = 10,
    downloaded: bool = False,
    last_used: bool = False,
    downloaded_percent: int = 0,
) -> Choice:
    return Choice(
        Source(
            tracker_id="ncore",
            torrent_id="1",
            trackers=trackers,
            info_hash="",
            file=TorrentFile(0, name, int(gib * GIB), 0),
            seeders=seeders,
            quality=quality,
            embedded_subtitles=subtitles,
            torrent_name=folder or name.rpartition(".")[0],
            torrent_size=int((total_gib or gib) * GIB),
            created_at=NOW - timedelta(days=days),
        ),
        downloaded=downloaded,
        last_used=last_used,
        downloaded_percent=100 if downloaded else downloaded_percent,
    )


SAMPLES = (
    _sample(
        "A.Kek.Vilagitotorony.2024.Extended.2160p.NF.WEB-DL.DV.Atmos.5.1.H.265.HUN.ENG-MiNTA.mkv",
        24.61,
        Quality(2160, True, "WEB-DL", ("hun", "eng"), "x265", "Atmos", "5.1", dolby_vision=True),
        *("nCore", "HunTorrent"),
        seeders=128,
        subtitles=("hun", "eng"),
        downloaded=True,
    ),
    _sample(
        "Kisvarosi.Mesek.S02E05.1080p.BluRay.DTS.5.1.x264.HUN-PELDA.mkv",
        3.42,
        Quality(1080, False, "BluRay", ("hun",), "x264", "DTS", "5.1"),
        "nCore",
        seeders=41,
        folder="Kisvarosi.Mesek.S02.1080p.BluRay.DTS.5.1.x264.HUN-PELDA",
        total_gib=34.8,
        days=400,
        last_used=True,
        downloaded_percent=42,
    ),
    _sample(
        "[Proba] Hoshi no Machi - 13 (1080p).mkv",
        1.31,
        Quality(1080, False, None, ("jpn",)),
        "Majomparádé",
        seeders=7,
        subtitles=("hun",),
        days=2,
    ),
    _sample("regi film.avi", 0.68, Quality(None, False, None), "nCore", seeders=0, days=3000),
)
