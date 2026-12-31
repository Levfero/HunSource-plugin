"""Each tracker against pages shaped like its own: login, search, paging and the hit and run list."""

from dataclasses import replace

import httpx2 as httpx
import pytest

from hunsource.areas.discovery import Credentials
from hunsource.areas.discovery._model import Query, TrackerHit
from hunsource.areas.discovery.trackers import available_trackers
from hunsource.areas.discovery.trackers._pages import read_cookies
from hunsource.areas.discovery.trackers.base import Tracker
from hunsource.core.errors import InvalidRequest, NotAllowed, Unavailable
from tests.tracker_sites import (
    ACCOUNT,
    HT_BROWSER,
    HT_COOKIE,
    IMDB,
    Site,
    bithumen,
    filelist,
    html,
    huntorrent,
    insane,
    iptorrents,
    majomparade,
)

pytestmark = pytest.mark.anyio

SITES = {
    "bithumen": bithumen,
    "insane": insane,
    "majomparade": majomparade,
    "huntorrent": huntorrent,
    "filelist": filelist,
    "iptorrents": iptorrents,
}
# What the first and the last result says: Hungarian, resolution from the category.
EXPECTED = {
    "bithumen": ((True, 720), (False, 480)),
    "insane": ((True, 720), (False, 480)),
    "majomparade": ((True, 720), (False, 480)),
    "huntorrent": ((True, 720), (False, 480)),
    "filelist": ((False, 720), (False, 480)),
    "iptorrents": ((False, 1080), (False, 480)),
}


NAMES = {"filelist": "F", "iptorrents": "", "huntorrent": ""}  # on the pages above; it is not needed


def test_every_tracker_is_covered():
    assert set(SITES) | {"ncore"} == set(available_trackers())


@pytest.fixture(params=SITES)
async def tracker_and_site(request):
    site = SITES[request.param]()
    tracker = available_trackers()[request.param](ACCOUNT, httpx.MockTransport(site.handle))
    yield tracker, site
    await tracker.close()


def summary(hit: TrackerHit) -> tuple[str, int]:
    return hit.torrent_id, hit.seeders


async def test_search_reads_every_page_and_only_the_right_title(tracker_and_site: tuple[Tracker, Site]):
    tracker, _ = tracker_and_site
    hits = await tracker.search(Query(IMDB))
    assert [summary(hit) for hit in hits] == [("1", 1234), ("3", 0)]
    assert tuple((hit.hungarian, hit.resolution) for hit in hits) == EXPECTED[tracker.id]
    assert hits[0].name == NAMES.get(tracker.id, "Film")
    assert all(hit.download_url.startswith(tracker.base_url) and "1" in hit.download_url for hit in hits[:1])


async def test_search_by_name_keeps_every_title_if_the_tracker_supports_it(tracker_and_site):
    tracker, site = tracker_and_site
    hits = await tracker.search(Query("matrix", by_name=True))
    if tracker.searches_names:
        assert [(hit.torrent_id, hit.imdb_id) for hit in hits] == [
            ("1", IMDB),
            ("2", "tt7654321"),
            ("3", IMDB),
        ]
    else:
        assert (hits, site.requests) == ([], [])


async def test_owed_seeds_are_read_from_its_own_list(tracker_and_site: tuple[Tracker, Site]):
    tracker, _ = tracker_and_site
    assert await tracker.owed_seeds() == {"1": None}


async def test_page_of_a_torrent_is_on_its_own_site(tracker_and_site: tuple[Tracker, Site]):
    page = tracker_and_site[0].page_of("1/2")
    assert page.startswith(tracker_and_site[0].base_url + "/")
    assert page.endswith("1%2F2")


async def test_wrong_password_is_refused_once_and_not_repeated(tracker_and_site: tuple[Tracker, Site]):
    tracker, site = tracker_and_site
    tracker.credentials = Credentials("anna", "rossz", cookie="sid=rossz")
    for _ in range(3):
        with pytest.raises(NotAllowed):
            await tracker.search(Query(IMDB))

    def is_login(request: httpx.Request) -> bool:
        # With a cookie there is nothing to send: opening a page without searching is the login.
        opens_page = request.url.path == "/browse/" and not request.url.query
        return opens_page if tracker.needs_cookie else request.method == "POST"

    assert len([request for request in site.requests if is_login(request)]) == 1


async def test_cookie_is_not_used_while_the_password_is_good(tracker_and_site: tuple[Tracker, Site]):
    tracker, site = tracker_and_site
    await tracker.search(Query(IMDB))
    sent = [request.headers.get("cookie") for request in site.requests]
    assert set(sent) == {HT_COOKIE if tracker.needs_cookie else None}
    assert tracker.credentials == ACCOUNT  # it is still what the user gave


@pytest.mark.parametrize("is_protected", [False, True])  # something in front of the site stops programs
async def test_cookie_is_for_when_the_password_is_refused(
    tracker_and_site: tuple[Tracker, Site], is_protected: bool
):
    tracker, site = tracker_and_site
    tracker.credentials = replace(ACCOUNT, password="rossz")
    form = site.login

    def login(request: httpx.Request) -> httpx.Response | None:
        site.logged_in = request.headers.get("cookie") == HT_COOKIE
        if is_protected and not site.logged_in:
            return httpx.Response(403, html="<title>Just a moment...</title>")
        return form(request)

    site.login = login
    assert len(await tracker.search(Query(IMDB))) == 2
    assert await tracker.owed_seeds() == {"1": None}
    assert len([r for r in site.requests if r.method == "POST"]) <= (0 if tracker.needs_cookie else 1)

    # When the password is good again, nothing may remain of the cookie.
    site.login, site.logged_in, tracker.credentials = form, tracker.needs_cookie, ACCOUNT
    await tracker.search(Query(IMDB))
    assert site.requests[-1].headers.get("cookie") == (HT_COOKIE if tracker.needs_cookie else None)


async def test_refused_password_is_not_repeated_while_the_cookie_is_in_doubt(
    tracker_and_site: tuple[Tracker, Site],
):
    tracker, site = tracker_and_site
    tracker.credentials = replace(ACCOUNT, password="rossz")
    form = site.login
    site.login = lambda request: httpx.Response(503) if "cookie" in request.headers else form(request)
    for _ in range(2):
        with pytest.raises((Unavailable, NotAllowed)):
            await tracker.search(Query(IMDB))
    assert len([r for r in site.requests if r.method == "POST"]) == (0 if tracker.needs_cookie else 1)


async def test_error_page_is_not_a_search_without_results(tracker_and_site: tuple[Tracker, Site]):
    tracker, site = tracker_and_site
    await tracker.log_in()
    site.pages = dict.fromkeys(site.pages, lambda _: httpx.Response(503, html="Karbantartás"))
    with pytest.raises(Unavailable, match="HTTP 503"):
        await tracker.search(Query(IMDB))


async def test_unavailable_list_is_never_taken_for_an_empty_one(tracker_and_site: tuple[Tracker, Site]):
    tracker, site = tracker_and_site
    for answer in (
        lambda _: httpx.Response(503),
        lambda _: httpx.Response(302, headers={"Location": "/karbantartas"}),
    ):
        site.pages = dict.fromkeys([*site.pages, "/karbantartas"], answer) | {
            "/karbantartas": lambda _: html("Karbantartás")
        }
        with pytest.raises(Unavailable):
            await tracker.owed_seeds()


@pytest.mark.parametrize(
    ("tracker_id", "page"),
    [
        (
            "bithumen",
            '<table id="torrenttable"><tbody><tr></tr><tr>' + "<td></td>" * 9 + "</tr></tbody></table>",
        ),
        ("insane", '<table class="torrenttable"><tbody><tr class="torrentrow"></tr></tbody></table>'),
        ("majomparade", '<article class="torrent-card"></article>'),
        ("huntorrent", '<a href="/logout.php">Ki</a><div class="poster-item" id="poster-1"></div>'),
        ("filelist", '<div class="torrentrow"></div>'),
        (
            "iptorrents",
            '<table id="torrents"><tbody><tr><td class="i"><img alt="TV/x264"></td></tr></tbody></table>',
        ),
    ],
)
async def test_changed_page_is_an_error_and_the_tracker_gets_some_rest(tracker_id, page):
    site = SITES[tracker_id]()
    site.pages = dict.fromkeys([*site.pages, "/", "/index.php", "/t"], lambda _: html(page))
    tracker = available_trackers()[tracker_id](ACCOUNT, httpx.MockTransport(site.handle))
    for _ in range(2):
        with pytest.raises(Unavailable, match="megváltozott"):
            await tracker.search(Query(IMDB))
    asked = len(site.requests)
    with pytest.raises(Unavailable, match="kihagyom"):
        await tracker.search(Query(IMDB))
    assert len(site.requests) == asked
    await tracker.close()


@pytest.mark.parametrize(
    ("rows", "expected"),
    [
        ('<tr><td><a href="details.php?id=5">F</a></td><td><img title="H&amp;R"></td></tr>', {"5"}),
        ('<tr><td><a href="details.php?id=5">F</a></td><td>Neîndeplinit</td></tr>', {"5"}),
        ('<tr><td><a href="details.php?id=5">Danger</a></td><td class="seeded"></td></tr>', set()),
        ("<tr><td>Nu există înregistrări</td></tr>", set()),
        ('<tr><td><a href="details.php?id=5">F</a></td><td>???</td></tr>', None),
        ("<tr><td>Altceva</td></tr>", None),
    ],
)
async def test_filelist_seeding_states(rows, expected):
    site = filelist()
    site.pages["/snatchlist.php"] = lambda _: html(f"<table>{rows}</table>")
    tracker = available_trackers()["filelist"](Credentials("anna", "jo"), httpx.MockTransport(site.handle))
    if expected is None:
        with pytest.raises(Unavailable):
            await tracker.owed_seeds()
    else:
        assert set(await tracker.owed_seeds()) == expected
    await tracker.close()


@pytest.mark.parametrize(
    ("tracker_id", "answer"),
    [
        ("huntorrent", html('<form id="loginForm"></form>')),
        ("iptorrents", html('<form action="do-login.php"></form>')),
        ("bithumen", httpx.Response(401)),
    ],
)
async def test_expired_session_is_noticed_without_a_redirect(tracker_id, answer):
    site = SITES[tracker_id]()
    tracker = available_trackers()[tracker_id](ACCOUNT, httpx.MockTransport(site.handle))
    await tracker.log_in()
    page = site.pages[tracker.list_page]
    expired = [answer]
    site.pages[tracker.list_page] = lambda request: expired.pop() if expired else page(request)
    assert len(await tracker.search(Query(IMDB))) == 2
    await tracker.close()


def huntorrent_tracker(
    site: Site, cookie: str | None = HT_COOKIE, browser: str | None = HT_BROWSER
) -> Tracker:
    credentials = Credentials("anna", "", cookie=cookie, user_agent=browser)
    return available_trackers()["huntorrent"](credentials, httpx.MockTransport(site.handle))


async def test_huntorrent_goes_on_with_the_session_of_the_browser(caplog):
    site = huntorrent()
    tracker = huntorrent_tracker(site, f"Cookie: lang=hu; {HT_COOKIE};")
    assert len(await tracker.search(Query(IMDB))) == 2
    assert await tracker.download("https://huntorrent.org/activity")
    assert {request.method for request in site.requests} == {"GET"}
    assert {request.headers["user-agent"] for request in site.requests} == {HT_BROWSER}
    assert "abc123" not in caplog.text + repr(tracker.credentials)
    await tracker.close()


@pytest.mark.parametrize(
    ("cookie", "browser"),
    [("sid=regi", HT_BROWSER), (HT_COOKIE, None), (HT_COOKIE, "Mozilla/5.0 (Android 16)")],
)
async def test_huntorrent_says_what_to_do_about_a_refused_cookie(cookie, browser):
    tracker = huntorrent_tracker(huntorrent(), cookie, browser)
    with pytest.raises(NotAllowed, match="add meg az újat"):
        await tracker.log_in()
    await tracker.close()


@pytest.mark.parametrize(
    "answer",
    [
        httpx.Response(403, html="<title>Just a moment...</title>"),
        httpx.Response(404, html="Nincs ilyen oldal"),
        httpx.Response(200, html="Karbantartás"),
    ],
)
async def test_huntorrent_only_believes_a_page_that_shows_it_is_logged_in(answer):
    site = huntorrent()
    site.pages["/browse/"] = lambda _: answer
    tracker = huntorrent_tracker(site)
    with pytest.raises(Unavailable, match=f"HTTP {answer.status_code}"):
        await tracker.log_in()
    await tracker.close()


async def test_huntorrent_account_without_a_cookie_is_not_tried():
    site = huntorrent()
    tracker = huntorrent_tracker(site, None)
    with pytest.raises(NotAllowed, match="add meg annak a sütijét"):
        await tracker.log_in()
    assert site.requests == []
    await tracker.close()


async def test_huntorrent_login_starts_with_a_clean_jar():
    site = huntorrent()
    tracker = huntorrent_tracker(site)
    tracker._http.cookies.set("sid", "lejart", domain=".huntorrent.org")  # the site has replaced it since
    await tracker.log_in()
    assert site.requests[-1].headers["cookie"] == HT_COOKIE
    await tracker.close()


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("a=1; b=2", {"a": "1", "b": "2"}),
        ("  cookie :a=1;b=x=y==; ;c; d=", {"a": "1", "b": "x=y=="}),
        ("Cookie: a=1;\r\n b=2\n", {"a": "1", "b": "2"}),
        ("", None),
        ("abcdef0123456789", None),
        ("név=érték", None),
    ],
)
def test_cookies_are_read_the_way_people_copy_them(text, expected):
    if expected is None:
        with pytest.raises(InvalidRequest, match="Ez nem süti"):
            read_cookies(text)
    else:
        assert read_cookies(text) == expected


async def test_huntorrent_cookie_is_followed_when_the_site_replaces_it():
    site = huntorrent()
    form = '<form id="loginForm"></form>'
    new = ["sid=masodik; Path=/", "uj=1; Domain=huntorrent.org; Path=/"]
    site.login = lambda _: httpx.Response(503)
    browse = site.pages["/browse/"]

    def replacing(request: httpx.Request) -> httpx.Response:
        response = browse(request)
        if request.url.query and new:
            response.headers["set-cookie"] = new.pop(0)
        return response

    site.pages["/browse/"] = replacing
    tracker = huntorrent_tracker(site)
    with pytest.raises(Unavailable):  # it must not matter later that the first login was not clear
        await tracker.search(Query(IMDB))
    site.login = lambda request: None if "sid=" in request.headers.get("cookie", "") else html(form)
    await tracker.search(Query(IMDB))
    assert tracker.has_new_cookie
    assert tracker.credentials.cookie == "sid=masodik; uj=1"
    await tracker.owed_seeds()
    assert site.requests[-1].headers["cookie"] == "sid=masodik; uj=1"  # each of them only once

    # A refused session leaves the last good cookie alone, even if the site sends an empty one.
    good = tracker.credentials
    site.login = lambda _: httpx.Response(200, html=form, headers={"set-cookie": "sid=ures; Path=/"})
    with pytest.raises(NotAllowed):
        await tracker.owed_seeds()
    assert tracker.credentials == good
    await tracker.close()


async def test_huntorrent_activity_reads_remaining_time_pages_and_settled():
    site = huntorrent()

    def activity(request: httpx.Request) -> httpx.Response:
        view, page = request.url.params.get("view"), request.url.params.get("p", "1")
        if view == "completed":
            return html(
                '<table class="seed-obligations-table"><tbody>'
                '<tr><td data-label="Torrent / méret"><a href="/details/9">Kész</a></td></tr>'
                "</tbody></table>"
            )
        if page == "1":
            return html(
                '<table class="seed-obligations-table"><tbody>'
                '<tr><td data-label="Torrent / méret"><a href="https://huntorrent.org/details/1">Egy</a></td>'
                '<td data-label="Seedidő">17,5 óra<small>Hátralévő: 30,5 óra</small>'
                '<small class="seed-partial-state">Részleges seeder · Hátralévő adat: 726 MB</small>'
                "</td></tr>"
                "</tbody></table>"
                '<nav class="list-pagination" data-page="1" data-pages="2"></nav>'
            )
        return html(
            '<table class="seed-obligations-table"><tbody>'
            '<tr><td data-label="Torrent / méret"><a href="/torrent/huntorrent/4">Kettő</a></td></tr>'
            "</tbody></table>"
            '<nav class="list-pagination" data-page="2" data-pages="2"></nav>'
        )

    site.pages["/activity"] = activity
    tracker = huntorrent_tracker(site)
    assert await tracker.owed_seeds() == {"1": "30,5 óra", "4": None}
    assert await tracker.settled_seeds() == {"9"}
    await tracker.close()


@pytest.mark.parametrize(
    "body",
    [
        "<div>Megváltozott oldal</div>",
        '<table class="seed-obligations-table"><tbody><tr><td>Nincs link</td></tr></tbody></table>',
        '<table class="seed-obligations-table"><tbody></tbody></table>'
        '<nav class="list-pagination" data-page="1" data-pages="99"></nav>',
    ],
)
async def test_huntorrent_activity_refuses_unreadable_list(body: str):
    site = huntorrent()
    site.pages["/activity"] = lambda _: html(body)
    tracker = huntorrent_tracker(site)
    with pytest.raises(Unavailable):
        await tracker.owed_seeds()
    await tracker.close()
