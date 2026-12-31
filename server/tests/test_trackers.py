import asyncio

import httpx2 as httpx
import pytest

from hunsource.areas.discovery import Credentials
from hunsource.areas.discovery._model import Query
from hunsource.areas.discovery.trackers.base import Tracker
from hunsource.areas.discovery.trackers.ncore import Ncore
from hunsource.core.errors import NotAllowed, Unavailable

pytestmark = pytest.mark.anyio
IMDB = "tt1234567"


@pytest.fixture
async def tracker(ncore):
    ncore.add("1", b"egy", imdb_id=IMDB)
    ncore.add("2", b"ketto", imdb_id="tt7654321")
    tracker = Ncore(Credentials("anna", ncore.password), ncore.transport)
    yield tracker
    await tracker.close()


async def test_parallel_requests_share_one_login(tracker: Tracker, ncore):
    results = await asyncio.gather(*(tracker.search(Query(IMDB)) for _ in range(5)))
    assert [[hit.torrent_id for hit in hits] for hits in results] == [["1"]] * 5
    assert ncore.logins == 1

    ncore.expire_session()
    await asyncio.gather(*(tracker.search(Query(IMDB)) for _ in range(5)))
    assert ncore.logins == 2


async def test_rejected_login_is_not_repeated_until_the_pause_ends(tracker: Tracker, ncore, monkeypatch):
    good, ncore.password = ncore.password, "mas"
    for _ in range(3):  # the tracker may lock the account after many failed attempts
        with pytest.raises(NotAllowed):
            await asyncio.wait_for(tracker.search(Query(IMDB)), 2)
    assert ncore.login_attempts == 1

    ncore.password = good
    monkeypatch.setattr("hunsource.areas.discovery.trackers.base._REJECTED_LOGIN_PAUSE_SECONDS", 0)
    assert len(await tracker.search(Query(IMDB))) == 1


async def test_owed_seeds_are_read_from_the_hit_and_run_page(tracker: Tracker, ncore):
    ncore.owed = ["12", "345"]
    ncore.time_left = {"345": "1 nap 2 óra"}
    assert await tracker.owed_seeds() == {"12": None, "345": "1 nap 2 óra"}
    ncore.owed = []
    assert await tracker.owed_seeds() == {}


async def test_settled_seeds_are_the_ones_with_nothing_left(tracker: Tracker, ncore):
    ncore.owed, ncore.time_left, ncore.settled = ["12", "345"], {"345": "27ó 2p"}, ["6", "78"]
    assert await tracker.owed_seeds() == {"12": None, "345": "27ó 2p"}
    assert await tracker.settled_seeds() == {"6", "78"}


async def test_unreadable_hit_and_run_page_is_an_error_not_an_empty_list(tracker: Tracker, ncore):
    for unreadable in (None, [""]):
        ncore.owed = unreadable
        with pytest.raises(Unavailable):
            await tracker.owed_seeds()
        with pytest.raises(Unavailable):
            await tracker.settled_seeds()


async def test_no_results_is_not_an_error(tracker: Tracker):
    assert await tracker.search(Query("tt0000001")) == []


@pytest.mark.parametrize("target", ["https://idegen.invalid/x", "http://ncore.pro/x", "https://xncore.pro/x"])
async def test_redirect_never_takes_the_session_elsewhere(target):
    asked: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        asked.append(str(request.url))
        location = {"/login.php": "/", "/letoltes": target}.get(request.url.path)
        return httpx.Response(302, headers={"Location": location}) if location else httpx.Response(200)

    tracker = Ncore(Credentials("a", "b"), httpx.MockTransport(handler))
    with pytest.raises(Unavailable, match="idegen"):
        await tracker.download("https://ncore.pro/letoltes")
    await tracker.close()
    assert asked[-1] == "https://ncore.pro/letoltes"


async def test_oversized_torrent_file_is_dropped(tracker: Tracker, monkeypatch):
    monkeypatch.setattr("hunsource.areas.discovery.trackers.base._MAX_TORRENT_BYTES", 2)
    [hit] = await tracker.search(Query(IMDB))
    with pytest.raises(Unavailable, match="túl nagy"):
        await tracker.download(hit.download_url)
