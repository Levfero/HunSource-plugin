"""Each tracker against pages shaped like its own: login, search, paging and the hit and run list.

The pages are built from what the StremHU Source parsers expect; they are not copies of live pages.
"""

from collections.abc import Callable
from dataclasses import dataclass, field

import httpx2 as httpx
import pytest

from hunsource.areas.discovery import Credentials
from hunsource.areas.discovery._model import Query, TrackerHit
from hunsource.areas.discovery.trackers import available_trackers
from hunsource.areas.discovery.trackers._pages import read_cookies
from hunsource.areas.discovery.trackers.base import Tracker
from hunsource.core.errors import InvalidRequest, NotAllowed, Unavailable

pytestmark = pytest.mark.anyio
IMDB = "tt0133093"
IMDB_LINK = f'<a href="https://www.imdb.com/title/{IMDB}/">IMDb</a>'
OTHER_LINK = '<a href="https://www.imdb.com/title/tt7654321/">IMDb</a>'
HT_COOKIE = "sid=abc123"
HT_BROWSER = "Mozilla/5.0 (Windows NT 10.0) Firefox/146.0"
ACCOUNT = Credentials("anna", "jo", cookie=HT_COOKIE, user_agent=HT_BROWSER)  # good for any of the sites


def html(body: str) -> httpx.Response:
    return httpx.Response(200, html=f"<html><body>{body}</body></html>")


@dataclass
class Site:
    """A tracker's website: `login` decides about a login request, `pages` serves everything else."""

    login: Callable[[httpx.Request], httpx.Response | None]
    login_page: str
    pages: dict[str, Callable[[httpx.Request], httpx.Response]]
    requests: list[httpx.Request] = field(default_factory=list)
    logged_in: bool = False

    def handle(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        if (response := self.login(request)) is not None:
            self.logged_in = response.headers.get("x-ok") == "1" or self.logged_in
            return response
        if not self.logged_in:
            return httpx.Response(302, headers={"Location": self.login_page})
        return self.pages[request.url.path](request)

    def searches(self, path: str, name: str) -> list[str]:
        return [r.url.params[name] for r in self.requests if r.url.path == path and name in r.url.params]


def form_login(post: str, page: str, *, ok: httpx.Response, bad: httpx.Response, form: str = "Belépés"):
    """A login form at `page` whose data goes to `post`; the password is "jo"."""

    def login(request: httpx.Request) -> httpx.Response | None:
        if request.method == "POST" and request.url.path == post:
            response = ok if "password=jo" in request.content.decode() else bad
            return httpx.Response(response.status_code, headers=response.headers, content=response.content)
        return html(form) if request.url.path == page else None

    return login


def redirect(target: str, *, ok: bool) -> httpx.Response:
    return httpx.Response(302, headers={"Location": target} | ({"x-ok": "1"} if ok else {}))


def paged(first: int, *pages: str) -> Callable[[httpx.Request], httpx.Response]:
    return lambda request: html(pages[int(request.url.params.get("page", first)) - first])


def bithumen() -> Site:
    def row(torrent_id: int, category: int, link: str, seeders: str = "1 234") -> str:
        cells = [f'<a href="?cat={category}">k</a>']
        cells += [
            f'<a href="details.php?id={torrent_id}">Film</a>'
            f'<a href="download.php/{torrent_id}/x.torrent">L</a>{link}'
        ]
        cells += ["", "", "", "", "", seeders, ""]
        return "<tr>" + "".join(f"<td>{cell}</td>" for cell in cells) + "</tr>"

    table = '<table id="torrenttable"><tbody><tr><td>fejléc</td></tr>{}</tbody></table>'
    return Site(
        form_login("/takelogin.php", "/login.php", ok=redirect("/", ok=True), bad=httpx.Response(401)),
        "/login.php",
        {
            "/": lambda _: html("Kezdőlap"),
            "/browse.php": paged(
                0,
                table.format(row(1, 31, IMDB_LINK) + row(2, 3, OTHER_LINK))
                + '<p id="pagertop"><b>Vissza</b><a href="?page=1"><b>Tovább</b></a></p>',
                table.format(row(3, 3, IMDB_LINK, "0")) + '<p id="pagertop"><b>Tovább</b></p>',
            ),
            "/index.php": lambda _: html('<div id="status"><a href="/userdetails.php?id=77">én</a></div>'),
            "/hitnrun.php": lambda request: html(
                '<table><tr><td><a href="/details.php?id=1">F</a></td></tr></table>'
                if request.url.params["id"] == "77"
                else ""
            ),
        },
    )


def insane() -> Site:
    def row(torrent_id: int, category: int, link: str, seeders: int) -> str:
        return f"""<tr class="torrentrow"><td><a href="browse.php?cat={category}">k</a></td>
        <td class="torrentmain"><a href="details.php?id={torrent_id}">Film</a>{link}</td>
        <td class="downloadlink"><a href="https://newinsane.info/download.php/{torrent_id}/kulcs">L</a></td>
        <td class="data"><span class="leftborder">{seeders}</span>
        <span class="leftborder">2</span></td></tr>"""

    table = '<table class="torrenttable"><tbody>{}</tbody></table>'
    next_page = '<div class="top pager center"><a class="pagernextlink" href="?page=1">&gt;</a></div>'
    return Site(
        form_login(
            "/login.php",
            "/login.php",
            ok=redirect("/index.php", ok=True),
            bad=redirect("/login.php", ok=False),
        ),
        "/login.php",
        {
            "/index.php": lambda _: html("Kezdőlap"),
            "/browse.php": paged(
                0,
                table.format(row(1, 27, IMDB_LINK, 1234) + row(2, 25, OTHER_LINK, 3)) + next_page,
                table.format(row(3, 42, IMDB_LINK, 0)),
            ),
            "/hitnrun.php": lambda _: html(
                '<table><tr><td><a href="details.php?id=1">F</a></td></tr></table>'
            ),
        },
    )


def majomparade() -> Site:
    def card(torrent_id: int, category: int, link: str, seeders: int) -> str:
        return f"""<article class="torrent-card">
        <a href="/torrents/?action=search&amp;categories[]={category}">k</a>
        <a href="/torrent/{torrent_id}">Film</a> <a href="/download/{torrent_id}">L</a>{link}
        <div class="torrent-card__side"><div class="t-stats"><a>9</a><a>{seeders}</a></div></div></article>"""

    pager = '<ul class="pagination"><li>1</li><li class="{}">&gt;</li></ul>'
    return Site(
        form_login(
            "/login/do",
            "/login",
            ok=httpx.Response(200, json={"success": True}, headers={"x-ok": "1"}),
            bad=httpx.Response(200, json={"success": False}),
        ),
        "/login",
        {
            "/torrents/": paged(
                0,
                card(1, 12, IMDB_LINK, 1234) + card(2, 11, OTHER_LINK, 3) + pager.format("next"),
                card(3, 13, IMDB_LINK, 0) + pager.format("next disabled"),
            ),
            "/hnr": lambda _: html(
                '<div id="main-section"><table><tr><td><a href="/torrent/1">F</a></td></tr></table></div>'
            ),
        },
    )


def huntorrent_login(request: httpx.Request) -> httpx.Response | None:
    if request.url.path == "/login/":
        return html('<title>HunTorrent - Belépés</title><form id="loginForm"></form>')
    has_session = HT_COOKIE in request.headers.get("cookie", "").split("; ")
    if has_session and request.headers["user-agent"] == HT_BROWSER:  # the session is tied to the browser
        return None
    return redirect("/login/", ok=False)


def huntorrent() -> Site:
    def row(torrent_id: int, category: str, link: str, seeders: int) -> str:
        return f"""<tr class="torrent-row" data-torrent-id="{torrent_id}" data-seeders="{seeders}">
        <td class="torrent-category"><img alt="{category}"></td><td>{link}</td>
        <td class="torrent-meta"><a href="/download/{torrent_id}/kulcs">L</a></td></tr>"""

    poster = f"""<div class="poster-item" id="poster-3">
    <div class="poster-category"><span>XviD/Külföldi</span></div>
    {IMDB_LINK}<div class="poster-stat"><span class="poster-stat-label">Seed</span>
    <span class="poster-stat-value"><a>0</a></span></div>
    <div class="poster-actions"><a href="/download/3/kulcs">L</a></div></div>"""
    table = "<table>{}</table>"
    first = table.format(row(1, "HD/Magyar", IMDB_LINK, 1234) + row(2, "HD/Magyar", OTHER_LINK, 3))

    def browse(request: httpx.Request) -> httpx.Response:
        if request.url.params.get("server_search") != "1":
            return html('<a href="/logout.php">Kilépés</a><div class="browse-skeleton-card"></div>')
        if request.url.params["page"] == "1":
            return html(first + '<a class="ht-pager-btn" href="/browse/?page=2">Következő</a>')
        return html(poster + '<a class="ht-pager-btn" href="/browse/?page=1">Előző</a>')

    def activity(request: httpx.Request) -> httpx.Response:
        if request.url.params.get("view") == "completed":
            return html('<table class="seed-obligations-table"><tbody></tbody></table>')
        return html(
            '<a href="/userdetails.php?id=77">én</a>'
            '<table class="seed-obligations-table"><tbody>'
            '<tr><td data-label="Torrent / méret">'
            '<a href="https://huntorrent.org/details/1">F</a>'
            "</td></tr></tbody></table>"
        )

    return Site(
        huntorrent_login,
        "/login/",
        {"/browse/": browse, "/activity": activity},
        logged_in=True,  # every request is judged by its cookie
    )


def filelist() -> Site:
    def row(torrent_id: int, category: int, link: str, seeders: int) -> str:
        cells = [
            f'<a href="browse.php?cat={category}">k</a>',
            f'<a href="details.php?id={torrent_id}">F</a>{link}',
        ]
        cells += [f'<a href="download.php?id={torrent_id}">L</a>', "", "", "", "", "", str(seeders)]
        return (
            '<div class="torrentrow">'
            + "".join(f'<div class="torrenttable">{c}</div>' for c in cells)
            + "</div>"
        )

    def snatched(torrent_id: int, state: str) -> str:
        return f'<tr><td><a href="details.php?id={torrent_id}">Hit And Run Film</a></td><td>{state}</td></tr>'

    return Site(
        form_login(
            "/takelogin.php",
            "/login.php",
            ok=redirect("/index.php", ok=True),
            bad=redirect("/login.php", ok=False),
            form='<form><input name="validator" value="v"><input name="username"></form>',
        ),
        "/login.php",
        {
            "/index.php": lambda _: html("Home"),
            "/browse.php": paged(
                0,
                row(1, 4, IMDB_LINK, 1234)
                + row(2, 4, OTHER_LINK, 3)
                + row(9, 99, IMDB_LINK, 1)
                + '<a href="/browse.php?page=1">2</a>',
                row(3, 1, "", 0) + '<a href="/browse.php?page=0">1</a>',
            ),
            "/snatchlist.php": lambda _: html(
                f"<table>{snatched(1, 'Seeding needed: 12h')}{snatched(2, 'Completed')}</table>"
            ),
        },
    )


def iptorrents() -> Site:
    def row(torrent_id: int, category: str, seeders: int) -> str:
        return f"""<tr><td class="i"><img alt="{category}"></td>
        <td class="al"><a href="/t/{torrent_id}">F</a></td>
        <td><a href="/download.php/{torrent_id}/f.torrent?torrent_pass=x">L</a></td>
        <td>{seeders}</td><td>1</td></tr>"""

    rows = row(3, "Movie/Xvid", 0) + row(1, "Movie/Web-DL", 1234) + row(9, "Games/PC", 50)

    def search(request: httpx.Request) -> httpx.Response:
        found = rows if request.url.params["q"] == IMDB.removeprefix("tt") else ""
        return html(f'<table id="torrents"><tbody>{found}</tbody></table>')

    return Site(
        form_login(
            "/do-login.php", "/login.php", ok=redirect("/t", ok=True), bad=redirect("/login.php", ok=False)
        ),
        "/login.php",
        {
            "/t": lambda request: search(request) if "q" in request.url.params else html(""),
            "/seeding_required.php": lambda _: html(
                '<table><tr id="line1"><td>F</td></tr><tr id="head"></tr></table>'
            ),
        },
    )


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


async def test_huntorrent_login_form_without_a_redirect_is_noticed():
    site = huntorrent()
    tracker = available_trackers()["huntorrent"](ACCOUNT, httpx.MockTransport(site.handle))
    await tracker.log_in()
    browse = site.pages["/browse/"]
    expired = [html('<form id="loginForm"></form>')]
    site.pages["/browse/"] = lambda request: expired.pop() if expired else browse(request)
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
    with pytest.raises(NotAllowed, match="csak böngészőben"):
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
    site.login = lambda request: None if "sid=" in request.headers.get("cookie", "") else html(form)
    browse = site.pages["/browse/"]

    def replacing(request: httpx.Request) -> httpx.Response:
        response = browse(request)
        if request.url.query and new:
            response.headers["set-cookie"] = new.pop(0)
        return response

    site.pages["/browse/"] = replacing
    tracker = huntorrent_tracker(site)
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
