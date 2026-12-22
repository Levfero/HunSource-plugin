"""A user with an age limit only gets what is known to be meant for that age."""

import pytest

from hunsource.areas.accounts import AgeLimit, Rights
from hunsource.areas.metadata._ages import age_of
from tests.swarm import torrent_file
from tests.test_web import PASSWORD, Browser

FAMILY, HORROR, UNRATED, ADULT, SHOW = (f"tt000000{number}" for number in range(1, 6))


@pytest.mark.parametrize(
    ("ratings", "age"),
    [
        ({"HU": ["12"], "DE": ["16"]}, 12),  # the Hungarian one counts, even if it is milder
        ({"HU": ["12", "16"]}, 16),  # several versions: the strictest
        ({"HU": ["KN"]}, 0),
        ({"HU": ["X"]}, 21),
        ({"HU": ["NR"], "DE": ["6"], "US": ["R"]}, 6),
        ({"NL": ["AL"]}, 0),
        ({"GB": ["12A"]}, 12),
        ({"US": ["PG"]}, 8),
        ({"US": ["PG-13"]}, 13),
        ({"US": ["NC-17", "NR"]}, 17),
        ({"US": ["TV-MA"]}, 17),
        ({"US": ["TV-Y7"]}, 7),
        ({"SG": ["PG13"]}, None),  # a country whose marks we do not know
        ({"US": ["NR"]}, None),
        ({}, None),
    ],
)
def test_age_behind_the_marks(ratings, age):
    assert age_of(ratings) == age


@pytest.fixture
def library(ncore, catalogs):
    """One torrent for each title."""
    catalogs.tmdb_rating(FAMILY, HU="6")
    catalogs.tmdb_rating(HORROR, HU="18")
    catalogs.tmdb_rating(UNRATED)
    catalogs.tmdb_rating(ADULT, adult=True, HU="12")
    catalogs.tmdb_rating(SHOW, series=True, DE="12")
    for number, imdb_id in enumerate((FAMILY, HORROR, UNRATED, ADULT)):
        ncore.add(str(number), torrent_file(f"Film.{number}.1080p", ["film.mkv"]), imdb_id=imdb_id)
    ncore.add("9", torrent_file("Show.S01.1080p", ["show.s01e01.mkv"]), imdb_id=SHOW)


@pytest.fixture
def server(run_server, library):
    with run_server() as server:
        server.call(server.services.metadata.set_tmdb_key, "kulcs")
        yield server


def limit(server, max_age: AgeLimit | None) -> None:
    user = server.call(server.services.accounts.by_api_key, server.api_key)
    server.call(server.services.accounts.change, user.id, user.name, Rights(max_age=max_age))


def playable(server, media_type: str, media_id: str) -> bool:
    return any("url" in stream for stream in server.streams(media_type, media_id))


@pytest.mark.parametrize(
    ("max_age", "expected"),
    [
        (None, [True, True, True, True, True]),
        (18, [True, True, False, False, True]),
        (16, [True, False, False, False, True]),
        (12, [True, False, False, False, True]),
        (6, [True, False, False, False, False]),
    ],
)
def test_only_what_is_meant_for_the_age_is_playable(server, max_age, expected):
    limit(server, max_age)
    films = [playable(server, "movie", imdb_id) for imdb_id in (FAMILY, HORROR, UNRATED, ADULT)]
    assert [*films, playable(server, "series", f"{SHOW}:1:1")] == expected


def test_list_tells_why_it_is_empty(server):
    limit(server, 12)
    (reason,) = server.streams("movie", HORROR)
    assert reason["description"] == "Ez a korhatárod fölött van (12 év)."
    (reason,) = server.streams("movie", UNRATED)
    assert "nem ismert a korhatára" in reason["description"]


def test_results_of_others_do_not_leak(server):
    """The results are stored for a minute, and a user without a limit may have asked before."""
    assert playable(server, "movie", HORROR)
    limit(server, 16)
    assert not playable(server, "movie", HORROR)


def test_failing_catalogue_is_asked_again(server, catalogs):
    limit(server, 12)
    rating = catalogs.answers.pop(f"api.themoviedb.org/3/find/{FAMILY}?")
    assert not playable(server, "movie", FAMILY)
    catalogs.answers[f"api.themoviedb.org/3/find/{FAMILY}?"] = rating
    assert playable(server, "movie", FAMILY)
    asked = len(catalogs.requests)
    assert playable(server, "movie", FAMILY)
    assert len(catalogs.requests) == asked


def test_nothing_is_playable_without_the_key(server):
    server.call(server.services.metadata.set_tmdb_key, None)
    limit(server, 18)
    assert not playable(server, "movie", FAMILY)


def test_every_other_way_is_closed_too(server):
    """By name anything could be found, and other programs would get every torrent."""
    key = server.api_key
    search = f"/api/{key}/stremio/catalog/movie/search/search=Film.1.json"
    horror = "hunsource:ncore:1"
    assert horror in {meta["id"] for meta in server.client.get(search).json()["metas"]}
    ways = {
        "page": f"/api/{key}/stremio/meta/movie/{horror}.json",
        "torrent": f"/api/{key}/torrent/ncore/1.torrent",
        "kodi": f"/api/{key}/kodi/imdb/{HORROR}/streams",
        "torznab": f"/api/torznab?t=search&q=Film&apikey={key}",
        "subtitles": f"/api/{key}/stremio/subtitles/movie/{HORROR}.json",
    }
    assert playable(server, "movie", horror)
    assert all(server.client.get(way).status_code == 200 for way in ways.values())
    assert server.client.get(ways["kodi"]).json()["streams"]

    limit(server, 18)
    assert not playable(server, "movie", horror)
    assert server.client.get(search).json() == {"metas": []}
    assert server.client.get(ways["page"]).status_code == 403
    assert server.client.get(ways["torrent"]).status_code == 403
    assert 'code="102"' in server.client.get(ways["torznab"]).text
    limit(server, 16)
    answer = server.client.get(ways["kodi"]).json()
    assert (answer["streams"], answer["errors"]) == ([], ["Ez a korhatárod fölött van (16 év)."])
    assert server.client.get(ways["subtitles"]).json() == {"subtitles": []}


def test_only_an_administrator_can_set_it(server):
    admin, child = Browser(server), Browser(server)
    admin("POST", "/session/setup", 204, {"name": "anna", "password": PASSWORD})
    user = admin("POST", "/users", 201, {"name": "bela", "password": PASSWORD})
    assert user["max_age"] is None
    address, limited = f"/users/{user['id']}", user | {"max_age": 12}
    server.call(server.services.metadata.set_tmdb_key, None)
    assert "TMDb-kulcs kell" in admin("PUT", address, 400, limited)["detail"]
    server.call(server.services.metadata.set_tmdb_key, "kulcs")
    assert admin("PUT", address, 200, limited)["max_age"] == 12
    admin("PUT", address, 422, limited | {"max_age": 13})
    # Leaving it out must not lift it.
    admin("PUT", address, 422, {"name": "bela", "is_admin": False})

    child.log_in("bela")
    assert child.user["max_age"] == 12
    child("PUT", address, 403, user)
    server.call(server.services.metadata.set_tmdb_key, None)
    assert admin("PUT", address, 200, limited | {"name": "béla"})["max_age"] == 12
