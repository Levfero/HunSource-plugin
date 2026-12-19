"""Copies of the data, and putting them back."""

import io
import os
import sqlite3
import time
import zipfile
from datetime import UTC, date, datetime, timedelta
from pathlib import Path

import pytest

from hunsource.__main__ import main
from hunsource.areas.discovery._store import TorrentFileRow
from hunsource.core.backup import Backup, _superfluous, restore
from hunsource.core.errors import InvalidRequest, NotFound
from hunsource.core.migrations import MIGRATIONS
from tests.swarm import torrent_file
from tests.test_web import PASSWORD, Browser

MOVIE = "tt1234567"


def names(server) -> list[str]:
    return [user.name for user in server.call(server.services.accounts.all)]


def test_backup_can_be_made_downloaded_and_put_back(run_server, tmp_path):
    data = tmp_path / "data"
    with run_server() as server:
        admin = Browser(server)
        admin("POST", "/session/setup", 204, {"name": "anna", "password": PASSWORD})
        assert admin("GET", "/backups") == []
        (data / "tls/own").mkdir(parents=True)
        (data / "tls/own/privkey.pem").write_text("régi")
        made = admin("POST", "/backups", 201)
        assert admin("GET", "/backups") == [made]
        admin("GET", "/backups/..%2Fsigning.key", 404)
        server.client.cookies = admin._cookies
        content = server.client.get(f"/web/backups/{made['name']}").content
        assert len(content) == made["size"]
        with zipfile.ZipFile(io.BytesIO(content)) as archive:
            assert set(archive.namelist()) == {"hunsource.db", "signing.key", "tls/own/privkey.pem"}
        server.call(server.services.accounts.create, "bela")
        (data / "tls/own/privkey.pem").write_text("új")
        with pytest.raises(InvalidRequest, match="még fut"):
            restore(data / "backups" / made["name"], data)
        assert names(server) == ["anna", "bela"]

    key = (data / "signing.key").read_text()
    (data / "signing.key").write_text("elromlott")
    downloaded = tmp_path / "letöltve.zip"
    downloaded.write_bytes(content)
    restore(downloaded, data)
    assert (data / "signing.key").read_text() == key
    assert (data / "tls/own/privkey.pem").read_text() == "régi"
    with run_server() as server:
        assert names(server) == ["anna"]
        # What was there before can be put back too.
        (before, _) = server.services.backups.all()
    restore(data / "backups" / before.name, data)
    with run_server() as server:
        assert names(server) == ["anna", "bela"]


def test_data_of_an_earlier_version_is_kept_before_it_is_changed(run_server, tmp_path):
    with run_server() as server:
        assert server.services.backups.all() == []
    database = sqlite3.connect(tmp_path / "data/hunsource.db")
    database.execute("ALTER TABLE torrent_files DROP COLUMN used_at")
    database.execute(f"PRAGMA user_version = {len(MIGRATIONS) - 1}")
    database.commit()
    database.close()
    with run_server() as server:
        (made,) = server.services.backups.all()
        with zipfile.ZipFile(server.services.backups.file(made.name)) as archive:
            archive.extract("hunsource.db", tmp_path / "ki")
    copy = sqlite3.connect(tmp_path / "ki/hunsource.db")
    assert copy.execute("PRAGMA user_version").fetchone() == (len(MIGRATIONS) - 1,)
    copy.close()


def archive_of(**files: bytes) -> bytes:
    target = io.BytesIO()
    with zipfile.ZipFile(target, "w") as archive:
        for name, content in files.items():
            archive.writestr(name.replace("_", "."), content)
    return target.getvalue()


def newer_database(folder: Path) -> bytes:
    database = sqlite3.connect(folder / "newer.db")
    database.execute(f"PRAGMA user_version = {len(MIGRATIONS) + 1}")
    database.close()
    return (folder / "newer.db").read_bytes()


def test_wrong_backup_changes_nothing(run_server, tmp_path, capsys, monkeypatch):
    with run_server():
        pass
    data = tmp_path / "data"
    before = (data / "hunsource.db").read_bytes()
    file = tmp_path / "mentes.zip"
    for content, problem in (
        (b"nem zip", "sérült"),
        (archive_of(valami_txt=b"x"), "nem a HunSource"),
        (archive_of(hunsource_db=b"x" * 5000), "sérült"),
        (archive_of(hunsource_db=newer_database(tmp_path)), "újabb változata"),
    ):
        file.write_bytes(content)
        with pytest.raises(InvalidRequest, match=problem):
            restore(file, data)
    with pytest.raises(NotFound):
        restore(tmp_path / "nincs.zip", data)
    assert (data / "hunsource.db").read_bytes() == before

    monkeypatch.setenv("HUNSOURCE_DATA_DIR", str(data))
    monkeypatch.setattr("sys.argv", ["hunsource", "restore", "nincs.zip"])
    assert main() == 1
    assert "Nincs ilyen mentés." in capsys.readouterr().err


def test_old_backups_are_removed():
    noon = datetime(2026, 1, 31, 12, tzinfo=UTC)
    hours = [0, 1, 2, 24, 26, 48, 72, 96, 120, 144, 168, 192]
    backups = [Backup(f"{ago}", noon - timedelta(hours=ago), 1) for ago in hours]
    assert [backup.name for backup in _superfluous(backups, date(2026, 1, 31))] == ["26", "168", "192"]


def test_a_backup_is_made_every_day(run_server, tmp_path, monkeypatch):
    monkeypatch.setattr("hunsource.core.backup._FIRST_LOOK_SECONDS", 0)
    monkeypatch.setattr("hunsource.core.backup._LOOK_SECONDS", 0.02)

    def wait_for(count: int) -> None:
        deadline = time.monotonic() + 5
        while len(backups.all()) < count:
            assert time.monotonic() < deadline
            time.sleep(0.01)
        time.sleep(0.1)  # there would be time for more

    with run_server() as server:
        backups = server.services.backups
        wait_for(1)
        (first,) = backups.all()
        yesterday = (datetime.now() - timedelta(days=1)).timestamp()
        os.utime(backups.file(first.name), (yesterday, yesterday))
        renamed = backups.file(first.name).rename(tmp_path / "data/backups/hunsource-2026-01-01-000000.zip")
        os.utime(renamed, (yesterday, yesterday))
        wait_for(2)
        assert len(backups.all()) == 2


def test_unused_torrent_files_are_forgotten(run_server, ncore, monkeypatch):
    for number in ("1", "2", "3"):
        ncore.add(number, torrent_file(f"Film{number}.1080p", ["film.mkv"]), imdb_id=MOVIE)
    with run_server() as server:
        discovery, retention = server.services.discovery, server.services.retention
        assert len(server.streams("movie", MOVIE)) == 3
        server.call(retention.watched, "abc", "ncore", "1")  # it is on the disk, so it is kept

        def set_age(session):
            for row in session.query(TorrentFileRow):
                row.used_at = datetime(2026, 1, 1)

        server.call(server.services.db.run, set_age)
        server.call(discovery.torrent_file, "ncore", "2")  # it is needed again
        day = timedelta(days=1)
        later = datetime.now(UTC).replace(tzinfo=None) + day
        server.call(retention.clean_up_if_time, later + day)
        left = {n for n in ("1", "2", "3") if server.call(discovery._stored, "ncore", n)}
        assert left == {"1", "2"}
