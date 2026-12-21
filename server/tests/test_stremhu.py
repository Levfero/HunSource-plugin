"""Moving in from StremHU Source, with a real torrent that the old server has partly downloaded."""

import asyncio
import sqlite3
import time
from pathlib import Path

import libtorrent as lt
import pytest
from itsdangerous import URLSafeSerializer

from hunsource.__main__ import main
from hunsource.areas.discovery import TrackerState
from hunsource.areas.preferences import Preferences
from hunsource.core.config import Config
from hunsource.startup import Services
from tests.swarm import PIECE, Swarm, torrent_file

KEY = "regi-alairo-kulcs"
# Only the tables and columns that matter, under the names the old server gave them.
TABLES = """
CREATE TABLE users (id VARCHAR PRIMARY KEY, username VARCHAR, api_key VARCHAR, role_id VARCHAR,
    password_hash TEXT, torrent_seed INTEGER, enable_fallback_subtitles BOOLEAN);
CREATE TABLE indexer_accounts (indexer_id VARCHAR PRIMARY KEY, username VARCHAR, password VARCHAR,
    totp_secret VARCHAR, download_full_torrent BOOLEAN);
CREATE TABLE torrent_files (indexer_id VARCHAR, torrent_id VARCHAR, info_hash VARCHAR, torrent_bytes BLOB,
    last_used_at DATETIME, PRIMARY KEY (indexer_id, torrent_id));
CREATE TABLE torrents (info_hash VARCHAR PRIMARY KEY, indexer_id VARCHAR, torrent_id VARCHAR,
    is_persisted BOOLEAN, full_download BOOLEAN, resume_bytes BLOB);
CREATE TABLE user_preference_definitions (id VARCHAR PRIMARY KEY, user_id VARCHAR, definition_id VARCHAR,
    "order" INTEGER);
CREATE TABLE system_preference_definitions (definition_id VARCHAR PRIMARY KEY, "order" INTEGER);
CREATE TABLE preference_definitions (id VARCHAR PRIMARY KEY, preference_id VARCHAR);
CREATE TABLE preference_definition_attributes (id VARCHAR PRIMARY KEY, definition_id VARCHAR,
    attribute_id VARCHAR, "order" INTEGER);
CREATE TABLE attribute_exclusions (id VARCHAR PRIMARY KEY, attribute_id VARCHAR, user_id VARCHAR);
INSERT INTO users VALUES ('1', 'dora', 'kulcs-dora', 'admin', '$argon2$x', 3, 1),
                         ('2', 'bela', 'kulcs-bela', 'user', NULL, NULL, 0);
INSERT INTO indexer_accounts VALUES ('ncore', 'anna', 'titok', NULL, 1),
                                    ('ismeretlen', 'a', 'b', NULL, 0);
INSERT INTO user_preference_definitions VALUES ('u1', '1', 'd1', 0), ('u2', '1', 'd2', 1),
    ('u3', '1', 'd3', 2), ('u4', '1', 'd5', 3), ('u5', '1', 'd6', 4);
INSERT INTO system_preference_definitions VALUES ('d4', 0);
INSERT INTO preference_definitions VALUES ('d1', 'resolution'), ('d2', 'audio-quality'), ('d3', 'language'),
                                          ('d4', 'language'), ('d5', 'site'), ('d6', 'source');
INSERT INTO preference_definition_attributes VALUES ('a', 'd1', '1080p', 0), ('b', 'd1', '2160p', 1),
    ('c', 'd1', '540p', 2), ('d', 'd3', 'hun', 1), ('e', 'd3', 'jap', 0), ('f', 'd4', 'eng', 0),
    ('g', 'd2', 'dts', 0), ('h', 'd2', 'truehd', 1), ('i', 'd5', 'majomparade', 0), ('j', 'd5', 'nincs', 1),
    ('k', 'd6', 'web-dl', 0);
INSERT INTO attribute_exclusions VALUES ('x', 'cam', NULL), ('y', '480p', '1'), ('z', 'hdr10', '1'),
                                        ('w', '3d', '1');
"""


def downloaded(torrent: bytes, folder: Path, pieces: int) -> bytes:
    """The state that the old server saved: it has the first few pieces in this folder."""
    params = lt.add_torrent_params()
    params.ti = lt.torrent_info(torrent)
    params.info_hashes = params.ti.info_hashes()
    params.save_path = str(folder)
    params.have_pieces = [piece < pieces for piece in range(params.ti.num_pieces())]
    return bytes(lt.write_resume_data_buf(params))


@pytest.fixture
def movie(tmp_path, ncore):
    with Swarm(tmp_path / "seed", "Film.2024.1080p", {"film.mkv": 20 * PIECE}) as swarm:
        ncore.add("100", swarm.torrent, imdb_id="tt1234567")
        yield swarm


@pytest.fixture
def old(tmp_path, movie) -> Path:
    """The data folder of the old server, which becomes ours too."""
    folder = tmp_path / "data"
    (folder / "system/database").mkdir(parents=True)
    (folder / "system/session_secret").write_text(KEY + "\n", encoding="utf-8")
    (folder / "downloads/Film.2024.1080p").mkdir(parents=True)
    half = movie.contents["film.mkv"][: 8 * PIECE]
    (folder / "downloads/Film.2024.1080p/film.mkv").write_bytes(half.ljust(20 * PIECE, b"\0"))
    database = sqlite3.connect(folder / "system/database/app.db")
    database.executescript(TABLES)
    other = torrent_file("Masik", ["masik.mkv"])
    with database:
        database.executemany(
            "INSERT INTO torrent_files VALUES ('ncore', ?, ?, ?, ?)",
            [
                ("100", "a", movie.torrent, "2026-01-02 03:04:05.000006"),
                ("200", "b", other, "2026-01-01 00:00:00"),
                ("300", "c", b"broken", "2026-01-01 00:00:00"),
            ],
        )
        state = downloaded(movie.torrent, folder / "downloads", 8)
        database.execute("INSERT INTO torrents VALUES ('a', 'ncore', '100', 1, NULL, ?)", (state,))
    database.close()
    return folder


def run(monkeypatch, folder: Path, *arguments: str) -> int:
    monkeypatch.setenv("HUNSOURCE_DATA_DIR", str(folder))
    monkeypatch.setattr("sys.argv", ["hunsource", *arguments])
    return main()


def test_everything_continues_after_moving_in(run_server, movie, old, monkeypatch, capsys):
    old_database = (old / "system/database/app.db").read_bytes()
    assert run(monkeypatch, old, "import-stremhu") == 0
    said = capsys.readouterr().out
    assert "2 felhasználó, 1 tracker, 1 torrent" in said
    assert "Ismeretlen tracker: ismeretlen" in said
    assert "ncore/300" in said

    movie.stop_seeding()  # what was downloaded is enough for the beginning
    with run_server(public_url=None) as server:
        assert server.client.get("/api/kulcs-bela/stremio/manifest.json").status_code == 200
        details = {"indexer_id": "ncore", "torrent_id": "100", "file_index": 0, "imdb_id": "tt1234567"}
        link = URLSafeSerializer(KEY, salt="stream-token").dumps(details)
        half = {"Range": f"bytes=0-{8 * PIECE - 1}"}
        answer = server.client.get(f"/api/kulcs-dora/stream/{link}", headers=half)
        assert answer.content == movie.contents["film.mkv"][: 8 * PIECE]
        # The rest is downloaded here.
        movie.resume_seeding()
        answer = server.client.get(f"/api/kulcs-dora/stream/{link}")
        assert answer.content == movie.contents["film.mkv"]

        (kept,) = server.call(server.services.retention.torrents)
        assert (kept.tracker_id, kept.is_kept) == ("ncore", True)
    assert (old / "system/database/app.db").read_bytes() == old_database
    assert (old / "downloads/Film.2024.1080p/film.mkv").is_file()


def test_accounts_and_preferences_are_translated(old, monkeypatch):
    assert run(monkeypatch, old, "import-stremhu") == 0
    services = Services(Config(data_dir=old))

    async def read() -> tuple[list[Preferences], list[TrackerState]]:
        await services.discovery.start()
        preferences = [await services.preferences.of(user.id) for user in await services.accounts.all()]
        await services.discovery.close()
        return preferences, services.discovery.trackers()

    (bela, dora), trackers = asyncio.run(read())
    services.db.close()
    assert [(state.id, state.username) for state in trackers if state.username] == [("ncore", "anna")]
    assert dora == Preferences(
        languages=("jpn", "hun"),
        resolutions=(1080, 2160, 720, 576),
        order=("resolution", "sound", "language", "tracker", "source", "seeders"),
        sounds=("DTS", "TrueHD"),
        trackers=("majomparade",),
        sources=("WEB-DL",),
        hide_3d=True,
        hidden_sources=("CAM",),
        hide_hdr=True,
        min_seeders=3,
        borrow_subtitles=True,
    )
    assert bela == Preferences(
        languages=("eng",),
        order=("language", "resolution", "seeders"),
        hidden_sources=("CAM",),
        hide_3d=False,
    )


def test_moving_in_needs_an_empty_server_and_an_old_one(old, tmp_path, monkeypatch, capsys):
    assert run(monkeypatch, tmp_path / "ures", "import-stremhu") == 1
    assert "nincs StremHU Source adatbázis" in capsys.readouterr().err
    assert run(monkeypatch, old, "import-stremhu") == 0
    key = (old / "signing.key").read_bytes()
    assert run(monkeypatch, old, "import-stremhu") == 1
    assert "Csak üres szerverre" in capsys.readouterr().err
    assert (old / "signing.key").read_bytes() == key


def test_moving_in_can_be_repeated_after_a_failure(old, monkeypatch, capsys):
    def refuse(*_: object, **__: object) -> None:
        raise PermissionError

    with monkeypatch.context() as broken:
        broken.setattr("tempfile.TemporaryFile", refuse)
        assert run(broken, old, "import-stremhu") == 1
    assert "--user root" in capsys.readouterr().err
    with monkeypatch.context() as broken:
        broken.setattr("hunsource.areas.engine.Engine.adopt", refuse)
        with pytest.raises(PermissionError):
            run(broken, old, "import-stremhu")
    assert run(monkeypatch, old, "import-stremhu") == 0
    assert "2 felhasználó, 1 tracker, 1 torrent" in capsys.readouterr().out


def test_forgetting_the_old_server_keeps_the_downloads(run_server, movie, old, monkeypatch, capsys):
    assert run(monkeypatch, old, "import-stremhu") == 0
    monkeypatch.setattr("builtins.input", lambda _: "nem")
    assert run(monkeypatch, old, "forget-stremhu") == 1
    assert (old / "system").exists()
    monkeypatch.setattr("builtins.input", lambda _: "Igen")
    assert run(monkeypatch, old, "forget-stremhu") == 0
    assert not (old / "system").exists()
    assert not (old / "downloads/Film.2024.1080p").exists()
    movie.stop_seeding()
    with run_server() as server:
        deadline = time.monotonic() + 5
        while server.services.engine.torrents()[0].size < 8 * PIECE:
            assert time.monotonic() < deadline
            time.sleep(0.05)


def test_torrent_without_a_saved_state_is_checked(run_server, movie, old, monkeypatch):
    database = sqlite3.connect(old / "system/database/app.db")
    with database:
        database.execute("UPDATE torrents SET resume_bytes = NULL")
    database.close()
    assert run(monkeypatch, old, "import-stremhu") == 0
    movie.stop_seeding()
    with run_server() as server:
        deadline = time.monotonic() + 10
        while server.services.engine.torrents()[0].size < 8 * PIECE:
            assert time.monotonic() < deadline
            time.sleep(0.05)
