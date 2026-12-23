"""Stand in for the websites of the trackers, except nCore, which has `fake_ncore.py`.

The pages are built from what the StremHU Source parsers expect; they are not copies of live pages.
"""

from collections.abc import Callable
from dataclasses import dataclass, field

import httpx2 as httpx

from hunsource.areas.discovery import Credentials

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
