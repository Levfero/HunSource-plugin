"""The Kodi add-on: pairing a device with a short code, and the list in the form that it expects."""

from datetime import timedelta

import pytest

from hunsource.areas.accounts import _pairing
from tests.swarm import PIECE, Swarm
from tests.test_web import Browser

SERIES = "tt1234567"
PASSWORD = "hosszú jelszó"


@pytest.fixture
def server(run_server):
    with run_server(public_url=None) as server:
        yield server


@pytest.fixture
def anna(server) -> Browser:
    browser = Browser(server)
    browser("POST", "/session/setup", 204, {"name": "anna", "password": PASSWORD})
    return browser


def status(server, device_code: str) -> dict:
    return server.client.get(f"/api/auth/pair/status/{device_code}").json()


def test_device_gets_the_key_after_the_user_approves_it(server, anna):
    assert server.client.get("/api/health").json()["success"]  # the add-on checks this first
    started = server.client.post("/api/auth/pair/init").json()
    assert len(started["userCode"]) == 4
    assert status(server, started["deviceCode"]) == {"status": "pending", "token": None}
    page = server.client.get("/activate", follow_redirects=False)
    assert page.headers["location"] == "/#/eszkoz"

    Browser(server)("POST", "/pairing", 401, {"code": started["userCode"]})
    anna("POST", "/pairing", 404, {"code": "x"})
    anna("POST", "/pairing", 204, {"code": f" {started['userCode']} "})
    assert status(server, started["deviceCode"]) == {"status": "linked", "token": server.api_key}


def test_code_expires(server, anna, monkeypatch):
    monkeypatch.setattr(_pairing, "_LIFETIME", timedelta(0))
    started = server.client.post("/api/auth/pair/init").json()
    assert status(server, started["deviceCode"])["status"] == "expired"
    anna("POST", "/pairing", 404, {"code": started["userCode"]})


def test_code_belongs_to_whoever_approved_it_first(server, anna):
    anna("POST", "/users", 201, {"name": "bela", "password": PASSWORD})
    bela = Browser(server)
    bela.log_in("bela")
    started = server.client.post("/api/auth/pair/init").json()
    anna("POST", "/pairing", 204, {"code": started["userCode"]})
    bela("POST", "/pairing", 404, {"code": started["userCode"]})
    assert status(server, started["deviceCode"])["token"] == server.api_key


def test_codes_cannot_be_guessed_or_used_up(server, anna):
    for _ in range(10):
        anna("POST", "/pairing", 404, {"code": "nincs"})
    anna("POST", "/pairing", 429, {"code": "nincs"})
    answers = [server.client.post("/api/auth/pair/init").status_code for _ in range(51)]
    assert answers == [200] * 50 + [429]


def test_list_in_the_form_of_the_addon(server, ncore, tmp_path):
    name = "Sorozat.S01E02.2160p.WEB-DL.TrueHD.Atmos.7.1.HDR.HUN.JAP.mkv"
    with Swarm(tmp_path / "seed", "Sorozat.S01", {name: PIECE}) as swarm:
        ncore.add("1", swarm.torrent, imdb_id=SERIES, seeders=4)
        address = f"/api/{server.api_key}/kodi/imdb/{SERIES}/streams"
        answer = server.client.get(address, params={"season": 1, "episode": 2}).json()
        (stream,) = answer["streams"]
        assert answer["errors"] == []
        assert (stream["torrentName"], stream["fileName"]) == ("Sorozat.S01", name)
        assert (stream["seeders"], stream["indexer"]["name"]) == (4, "nCore")
        about = {(item["preferenceId"], item["id"]) for item in stream["mediaAttributes"]}
        assert {
            ("language", "hun"),
            ("language", "jap"),
            ("resolution", "2160p"),
            ("video-quality", "hdr10"),
            ("audio-spatial", "atmos"),
        } <= about
        assert server.client.get(stream["url"]).content == swarm.contents[name]
        assert server.client.get(address, params={"season": 1, "episode": 9}).json()["streams"] == []
        assert server.client.get(address.replace(SERIES, "tt12x")).status_code == 400
