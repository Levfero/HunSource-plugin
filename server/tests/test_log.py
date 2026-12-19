"""The log: everything is in it, except for secrets."""

import logging
import sqlite3
import threading
import time

import httpx2 as httpx
import pytest
import uvicorn
from fastapi import FastAPI

from hunsource.core import log as module
from hunsource.core.log import RecentLog
from tests.swarm import listen_address, port_of

KEY = "0f8fad5b-d9cb-469f-a165-70867728950e"
own, foreign = logging.getLogger("hunsource.proba"), logging.getLogger("uvicorn.error")


@pytest.fixture
def folder(tmp_path):
    return tmp_path / "logs"


@pytest.fixture(autouse=True)
def every_level():
    root, before = logging.getLogger(), logging.getLogger().level
    root.setLevel(logging.INFO)
    yield
    root.setLevel(before)


def texts(log: RecentLog, **options) -> list[str]:
    return [line.text for line in log.lines(100, **options)]


def test_lines_survive_a_restart(folder):
    for number in range(3):
        with RecentLog(folder) as log:
            own.info("%d. indulás", number)
            assert texts(log) == [f"{earlier}. indulás" for earlier in range(number + 1)]
    own.info("senki nem figyel")
    with (folder / "hunsource.log").open("a", encoding="utf-8") as file:
        file.write('["2026-01-01T10:')  # a power failure
    with RecentLog(folder) as log:
        own.warning("utána")
        assert texts(log) == ["0. indulás", "1. indulás", "2. indulás", "utána"]
        assert (log.lines(1)[0].level, log.lines(1)[0].origin) == ("WARNING", "hunsource.proba")


def test_files_do_not_grow_for_ever(folder, monkeypatch):
    monkeypatch.setattr(module, "_MAX_BYTES", 2000)
    with RecentLog(folder) as log:
        for number in range(200):
            own.info("sor %d", number)
        assert len(log.lines(5000)) == 200
    assert sum(file.stat().st_size for file in folder.iterdir()) <= 4000
    with RecentLog(folder) as log:
        assert texts(log)[-1] == "sor 199"


def test_log_works_without_a_writable_folder(folder):
    folder.write_text("ez nem mappa")
    with RecentLog(folder) as log:
        own.info("mégis")
        assert texts(log)[-1] == "mégis"
        assert "nem menthető" in texts(log)[0]


def test_search_and_problems(folder):
    with RecentLog(folder) as log:
        own.info("Törölt torrent: Film")
        own.error("Torrenthiba")
        foreign.warning("valami")
        assert texts(log, search="TORRENT") == ["Törölt torrent: Film", "Torrenthiba"]
        assert texts(log, search="uvicorn") == ["valami"]
        assert texts(log, only_problems=True) == ["Torrenthiba", "valami"]
        assert [line.text for line in log.lines(1, search="torrent")] == ["Torrenthiba"]


@pytest.mark.parametrize(
    ("text", "shown"),
    [
        (
            f"GET https://anna:titok@host.hu:81/api/{KEY}/x?passkey=abc failed",
            "GET https://host.hu:81/… failed",
        ),
        (f"user {KEY} left", "user … left"),
        ("passkey=abc123, uid: 5", "passkey=…, uid: 5"),
        ("{'Authorization': 'Bearer', 'x': 1}", "{'Authorization': '…', 'x': 1}"),
        ("Application startup complete.", "Application startup complete."),
        (
            "Uvicorn running on http://0.0.0.0:7070 (Press CTRL+C)",
            "Uvicorn running on http://0.0.0.0:7070/… (Press CTRL+C)",
        ),
    ],
)
def test_lines_of_other_packages_are_cleaned(folder, text, shown):
    with RecentLog(folder) as log:
        foreign.info(text)
        assert texts(log) == [shown]


def test_our_own_lines_stay_whole(folder):
    with RecentLog(folder) as log:
        own.info("Kézzel törölt torrent: %s", "a1" * 20)
        assert texts(log) == [f"Kézzel törölt torrent: {'a1' * 20}"]


def test_unexpected_error_tells_the_place_but_not_its_text(folder):
    with RecentLog(folder) as log:
        try:
            try:
                int("titkos-jelszó")
            except ValueError as error:
                raise RuntimeError("https://x/titkos-jelszó") from error
        except RuntimeError:
            own.exception("Váratlan hiba.")
        (text,) = texts(log)
    first, *places = text.splitlines()
    assert first == "Váratlan hiba."
    assert "titkos" not in text.replace('int("titkos-jelszó")', "").replace('"https://x/titkos-jelszó"', "")
    assert places[-1] == "RuntimeError"
    assert "ValueError" in places
    assert any("test_log.py:" in place for place in places)


@pytest.mark.parametrize(
    ("error", "shown"),
    [
        (TypeError("can't subtract offset-naive and offset-aware datetimes"), "TypeError: can't subtract"),
        (sqlite3.OperationalError("database is locked"), "OperationalError: database is locked"),
        (OSError(28, "No space left on device", "/data/Titkos.Film.mkv"), "OSError: No space left on device"),
        (KeyError("titkos"), "KeyError"),
        (ExceptionGroup("több", [TypeError("x"), ValueError("titkos")]), "ValueError"),
    ],
)
def test_harmless_texts_are_kept(folder, error, shown):
    with RecentLog(folder) as log:
        own.error("Hiba.", exc_info=error)
        (text,) = texts(log)
    assert shown in text
    assert "titkos" not in text.lower()


def test_error_that_was_turned_into_text_is_shortened(folder):
    with RecentLog(folder) as log:
        foreign.error(
            'Traceback (most recent call last):\n  File "/app/x.py", line 5, in start\n    connect(url)\n'
            "    ~~~~^^^^\npydantic.ValidationError: 1 validation error\n  input_value='titkos'\n"
        )
        assert texts(log) == ['  File "/app/x.py", line 5, in start\npydantic.ValidationError']


def test_crash_while_answering_is_in_the_log(folder):
    """The web server writes about these, on its own logger."""
    app, address = FastAPI(), listen_address()

    @app.get("/{key}")
    async def crash(key: str) -> None:
        raise RuntimeError(f"rossz kulcs: {key}")

    options = uvicorn.Config(app, port=port_of(address), log_config=None, access_log=False)
    server = uvicorn.Server(options)
    with RecentLog(folder) as log:
        thread = threading.Thread(target=server.run)
        thread.start()
        while not server.started:
            time.sleep(0.01)
        assert httpx.get(f"http://{address}/{KEY}").status_code == 500
        server.should_exit = True
        thread.join()
        (problem,) = log.lines(10, only_problems=True)
    assert problem.text.startswith("Exception in ASGI application\n")
    assert "test_log.py" in problem.text
    assert problem.text.endswith("RuntimeError")
    assert KEY not in (folder / "hunsource.log").read_text("utf-8")
