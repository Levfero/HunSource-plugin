"""A search from the player's identifier to the stream list: names, numbers and trackers together."""

from datetime import date

import pytest

from hunsource.areas.discovery._titles import is_about, queries
from hunsource.areas.metadata import Episode, Media
from tests.swarm import torrent_file

SHOW = "tt1234567"


def names(streams: list[dict]) -> list[str]:
    return [stream["behaviorHints"]["filename"] for stream in streams if "url" in stream]


def test_anime_is_found_by_its_number_from_the_beginning(run_server, ncore, catalogs):
    catalogs.cinemeta(SHOW, "One Piece", seasons={1: 61, 2: 16, 3: 14}, genres=["Anime"])
    ncore.add(
        "1", torrent_file("One Piece Batch", ["One Piece - 061.mkv", "One Piece - 062.mkv"]), imdb_id=SHOW
    )
    ncore.add(
        "2", torrent_file("One.Piece.S02", ["One.Piece.S02E01.mkv", "One.Piece.S02E02.mkv"]), imdb_id=SHOW
    )
    with run_server() as server:
        found = names(server.streams("series", f"{SHOW}:2:1"))
        assert sorted(found) == ["One Piece - 062.mkv", "One.Piece.S02E01.mkv"]


def test_kitsu_identifier_works_like_any_other(run_server, ncore, catalogs):
    video = {"id": "kitsu:12:3", "imdbSeason": 1, "imdbEpisode": 3}
    catalogs.answers["meta/series/kitsu:12.json"] = {
        "meta": {"name": "One Piece", "imdb_id": SHOW, "videos": [video]}
    }
    ncore.add("1", torrent_file("One.Piece.S01", ["One.Piece.S01E03.mkv"]), imdb_id=SHOW)
    with run_server() as server:
        for media_id in ("kitsu:12:3", "anime:kitsu:12:3"):
            assert names(server.streams("anime", media_id)) == ["One.Piece.S01E03.mkv"]


def test_both_imdb_entries_of_a_series_are_searched(run_server, ncore):
    ncore.add("1", torrent_file("DBZ.E001", ["DBZ.E001.mkv"]), imdb_id="tt0121220")
    ncore.add("2", torrent_file("Dragon.Ball.Z.S01", ["DBZ.S01E01.mkv"]), imdb_id="tt0214341")
    with run_server() as server:
        assert len(names(server.streams("series", "tt0121220:1:1"))) == 2


def test_torrents_without_an_imdb_identifier_are_found_by_name(run_server, ncore, catalogs):
    catalogs.cinemeta(SHOW, "A visszavágó: Kapj el", seasons={1: 10})
    ncore.add("1", torrent_file("A.Visszavago.S01.1080p", ["a.visszavago.s01e02.mkv"]), imdb_id=None)
    ncore.add("2", torrent_file("Visszavagott.Film.S01", ["visszavagott.s01e02.mkv"]), imdb_id=None)
    ncore.add("3", torrent_file("A.Visszavago.S01.720p", ["masik.s01e02.mkv"]), imdb_id="tt7654321")
    with run_server() as server:
        assert names(server.streams("series", f"{SHOW}:1:2")) == ["a.visszavago.s01e02.mkv"]


def test_without_a_known_identifier_only_unlisted_torrents_are_shown(run_server, ncore, catalogs):
    """What is listed under an identifier could be anything with this title, and a viewer could not tell."""
    catalogs.answers["api.tvmaze.com/lookup/shows?thetvdb=7"] = {
        "name": "Sorozat",
        "externals": {"imdb": None},
    }
    ncore.add("1", torrent_file("Sorozat.S01.720p", ["masik.s01e02.mkv"]), imdb_id="tt7654321")
    ncore.add("2", torrent_file("Sorozat.S01.1080p", ["sorozat.s01e02.mkv"]), imdb_id=None)
    with run_server() as server:
        assert names(server.streams("series", "tvdb:7:1:2")) == ["sorozat.s01e02.mkv"]
        assert ncore.downloads == ["2"]


def test_next_title_is_searched_if_nothing_fits(run_server, ncore, catalogs):
    catalogs.cinemeta(SHOW, "The Office", seasons={1: 6})
    ncore.add("1", torrent_file("The.Office.Girls.S01", ["the.office.girls.s01e01.mkv"]), imdb_id=None)
    ncore.add("2", torrent_file("The.Office.Season.1", ["the.office.s01e01.mkv"]), imdb_id=None)
    with run_server() as server:
        assert names(server.streams("series", f"{SHOW}:1:1")) == ["the.office.s01e01.mkv"]
        assert ncore.names == ["office s01", "the office"]
        assert ncore.downloads == ["1", "2"]


def test_what_is_found_by_name_in_time_is_shown(run_server, ncore, catalogs, late):
    late.append("2")
    catalogs.cinemeta(SHOW, "Film")
    for number in range(1, 5):
        ncore.add(str(number), torrent_file(f"Film.CD{number}", [f"film.{number}.mkv"]), imdb_id=None)
    with run_server() as server:
        assert names(server.streams("movie", SHOW)) == ["film.1.mkv", "film.3.mkv", "film.4.mkv"]


def test_name_search_is_not_needed_if_there_are_results(run_server, ncore, catalogs):
    catalogs.cinemeta(SHOW, "Film")
    ncore.add("1", torrent_file("Film.2024", ["film.mkv"]), imdb_id=SHOW)
    with run_server() as server:
        assert names(server.streams("movie", SHOW)) == ["film.mkv"]
        assert (ncore.searches, catalogs.requests) == (1, [])


def test_results_return_as_soon_as_the_tracker_does(run_server, ncore):
    ncore.add("1", torrent_file("Film.2024", ["film.mkv"]), imdb_id=SHOW)
    with run_server() as server:
        ncore.is_down = True
        (notice,) = server.streams("movie", SHOW)
        assert "nCore" in notice["description"]
        ncore.is_down = False
        assert names(server.streams("movie", SHOW)) == ["film.mkv"]


def test_log_tells_what_was_asked_and_found(run_server, ncore, catalogs, caplog):
    caplog.set_level("INFO")
    catalogs.cinemeta(SHOW, "Sorozat", seasons={1: 10, 2: 10})
    ncore.add("1", torrent_file("Sorozat.S02", ["Sorozat.S02E03.mkv"]), imdb_id=SHOW)
    with run_server() as server:
        assert names(server.streams("series", f"{SHOW}:2:3")) == ["Sorozat.S02E03.mkv"]
    lines = [line for line in caplog.messages if f"imdb {SHOW} 2x3" in line]
    assert [line.split(":")[0] for line in lines] == ["Kérés", "Trackerek", "Értelmezés", "Találat"]
    assert "nCore 1" in lines[1]
    assert "cím: Sorozat; rész: 2x3, 13" in lines[2]
    assert "1 lejátszható, az első: Sorozat.S02E03.mkv" in lines[3]


def test_log_tells_which_titles_were_searched_and_which_tracker_failed(run_server, ncore, catalogs, caplog):
    caplog.set_level("INFO")
    catalogs.cinemeta(SHOW, "Film")
    with run_server() as server:
        assert names(server.streams("movie", SHOW)) == []
        ncore.is_down = True
        server.streams("movie", "tt7654321")
    assert f"Trackerek: imdb {SHOW}, név szerint: film: nCore 0" in caplog.messages
    assert "Trackerek: imdb tt7654321: nCore 0 (Az nCore váratlan választ adott.)" in caplog.messages


def test_identifier_that_cannot_be_read_is_in_the_log(run_server, caplog):
    with run_server() as server:
        response = server.client.get(f"/api/{server.api_key}/stremio/stream/series/ismeretlen:12:1:1.json")
        assert response.status_code == 400
    assert "Nem értelmezhető azonosító a lejátszótól: 'ismeretlen:12:1:1'" in caplog.messages


def test_unknown_identifier_is_explained_to_the_viewer(run_server):
    with run_server() as server:
        (notice,) = server.streams("movie", "tmdb:404")
        assert "katalógus" in notice["description"]


@pytest.mark.parametrize(
    ("media", "expected"),
    [
        (
            Media((), ("The Office: Extra", "Az iroda"), (Episode(2, 3),)),
            ["office s02", "the office extra", "office", "iroda s02", "az iroda", "iroda"],
        ),
        (
            Media(
                ("tt6758316",),
                ("Formula 1",),
                (Episode(2026, 124),),
                aired=date(2026, 12, 6),
                round_number=23,
            ),
            ["formula 1 2026 12 06", "formula 1 2026 r23", "formula 1 2026", "formula 1"],
        ),
        (
            Media((), ("One Piece",), (Episode(20, 3), Episode(None, 880))),
            ["one piece 880", "one piece s20", "one piece"],
        ),
        (Media((), ("Rurouni Kenshin",)), ["rurouni kenshin"]),
        (Media((), ("Ocean's Eleven",)), ["oceans eleven"]),
    ],
)
def test_queries(media, expected):
    assert queries(media) == expected


@pytest.mark.parametrize(
    ("name", "media", "expected"),
    [
        ("Dune.Part.Two.2024.1080p", Media((), ("Dűne", "Dune"), year=2024), True),
        ("Dune.1984.1080p", Media((), ("Dune",), year=2021), False),
        ("Dune.2022.1080p", Media((), ("Dune",), year=2021), True),
        ("Avengers.Infinity.War.2018", Media((), ("Avengers: Endgame",), year=2019), False),
        ("Avengers.Endgame.2019", Media((), ("Avengers: Endgame",), year=2019), True),
        ("Bosszuallok.2019.HUN", Media((), ("Bosszúállók: Végjáték",), year=2019), True),
        ("Dunes.of.Mars.2021", Media((), ("Dune",), year=2021), False),
        ("A.Dune.1080p", Media((), ("Dune",)), True),
        ("A.Dune.utan", Media((), ("Dune",)), False),
        # Without a year, a short title has to stand on its own.
        ("Ultraman - S01E08 - The Lawless Monster Zone 1080p", Media((), ("The Lawless",), year=1950), False),
        ("The.Lawless.1950.1080p.WEB-DL", Media((), ("The Lawless",), year=1950), True),
        ("Freaks.and.Geeks.720p", Media((), ("Freaks",), year=1932), False),
        ("Horror.of.Dracula.720p", Media((), ("Dracula",), year=1931), False),
        ("Dracula.720p.BluRay", Media((), ("Dracula",), year=1931), True),
        ("It.Follows.720p", Media((), ("It",), year=2017), False),
        ("A hajsza 720p", Media((), ("A hajsza",), year=2012), True),
        ("Hajsza.mkv", Media((), ("A hajsza",), year=2012), True),
        ("Hajsza a gyémántokért", Media((), ("A hajsza",), year=2012), False),
        ("The Chase - A hajsza 1080p", Media((), ("A hajsza",), year=2012), True),
        ("Visszavágó [rendezői változat] 1080p", Media((), ("Visszavágó",), year=1987), True),
        ("The.Wild.Robot.2160p.UHD", Media((), ("The Wild Robot",), year=2024), True),
        ("Bud.Spencer.Piedone.A.Zsaru.XviD.Hun", Media((), ("Piedone, a zsaru",), year=1973), True),
        ("Bud.Spencer.Piedone.Egyiptomban.XviD", Media((), ("Piedone Egyiptomban",), year=1980), True),
        ("Hajszál híján szeretem", Media((), ("Hajszál híján",), year=1999), False),
        ("Dracula.Blu-Ray.1080p", Media((), ("Dracula",), year=1931), True),
        # Another part is another movie, but the wanted one may have a number too.
        ("Shrek.2.DVDRip.Hun", Media((), ("Shrek",), year=2001), False),
        ("Shrek2.720p.BluRay", Media((), ("Shrek 2",), year=2004), True),
        ("Dune.Part.Two.1080p", Media((), ("Dune",), year=2021), False),
        ("How.to.Train.Your.Dragon.2.720p", Media((), ("How to Train Your Dragon",), year=2010), False),
        # A year does not make another movie with the same words the wanted one.
        ("It.Comes.at.Night.2017.1080p", Media((), ("It",), year=2017), False),
        ("It.2017.1080p", Media((), ("It",), year=2017), True),
        ("It (2017) 1080p", Media((), ("It",), year=2017), True),
        ("It.Chapter.One.2017.1080p", Media((), ("It",), year=2017), True),
        ("What.Goes.Up.2009.1080p", Media((), ("Up",), year=2009), False),
        ("Between.Us.2019.1080p", Media((), ("Us",), year=2019), False),
        ("Us.2019.1080p", Media((), ("Us",), year=2019), True),
        ("Alien.Covenant.2017.720p", Media((), ("Alien",), year=2017), False),
        ("Saw.II.2005.1080p", Media((), ("Saw",), year=2004), False),
        ("Saw.2.2005.1080p", Media((), ("Saw",), year=2004), False),
        ("Dune.Part.One.2021.2160p", Media((), ("Dune",), year=2021), True),
        ("1917.2019.1080p", Media((), ("1917",), year=2019), True),
        ("James.Bond.Skyfall.2012.1080p", Media((), ("Skyfall",), year=2012), True),
        ("Gravitacio.Gravity.2013.HUN", Media((), ("Gravitáció", "Gravity"), year=2013), True),
        ("Logan.Lucky.2017.1080p", Media((), ("Logan", "Logan - Farkas"), year=2017), False),
        ("Logan.2017.1080p", Media((), ("Logan - Farkas",), year=2017), True),
        ("Avengers.4.Endgame.2019", Media((), ("Avengers: Endgame",), year=2019), True),
        ("Watchmen.Ultimate.Cut.2009", Media((), ("Watchmen",), year=2009), True),
        ("US.Open.2019.Final.720p", Media((), ("Us",), year=2019), False),
        ("Avatar.Extended.Collectors.Edition.2009", Media((), ("Avatar",), year=2009), True),
        (
            "Star.Wars.The.Last.Jedi.2017",
            Media((), ("Star Wars: Episode VIII - The Last Jedi",), year=2017),
            True,
        ),
        # This is not the season of a series.
        ("Open.Season.2.2008.1080p", Media((), ("Open Season 2",), year=2008), True),
        ("10x10.2018.1080p", Media((), ("10x10",), year=2018), True),
        ("21.Jump.Street.2012.1080p", Media((), ("21 Jump Street",), year=2012), True),
        ("12.Angry.Men.720p", Media((), ("12 Angry Men",), year=1957), True),
        # A number of the title is not the year of the release.
        ("Blade.Runner.2049.1080p", Media((), ("Blade Runner 2049",), year=2017), True),
        ("1917.1080p.BluRay", Media((), ("1917",), year=2019), True),
        # The original is older than the remake.
        ("DuckTales.1987.S01.DVDRip", Media((), ("DuckTales",), (Episode(1, 1),), year=2017), False),
        ("DuckTales (1987) S01 DVDRip", Media((), ("DuckTales",), (Episode(1, 1),), year=2017), False),
        ("The.War.S01E01.1858-1961.1080p", Media((), ("The War",), (Episode(1, 1),), year=2017), True),
        ("DuckTales.2017.S01.720p", Media((), ("DuckTales",), (Episode(1, 1),), year=2017), True),
        ("DuckTales.2020.S03.720p", Media((), ("DuckTales",), (Episode(3, 1),), year=2017), True),
        ("1923.S01.1080p", Media((), ("1923",), (Episode(1, 1),), year=2022), True),
        ("The.Office.US.S02", Media((), ("The Office",), (Episode(2, 1),), year=2005), True),
        # The rest of the name belongs to the title: this is another series.
        ("Dexter.Original.Sin.S01.1080p.WEB-DL", Media((), ("Dexter",), (Episode(1, 1),)), False),
        ("Dexter - Original Sin (2024)", Media((), ("Dexter",), (Episode(1, 1),)), False),
        ("Star.Wars.Rebels.S01", Media((), ("Star Wars: The Clone Wars",), (Episode(1, 1),)), False),
        ("Star.Wars.The.Clone.Wars.S01", Media((), ("Star Wars: The Clone Wars",), (Episode(1, 1),)), True),
        ("Dexter.2006.S01", Media((), ("Dexter",), (Episode(1, 1),)), True),
        ("Dexter.COMPLETE.720p", Media((), ("Dexter",), (Episode(1, 1),)), True),
        ("Dexter 1. évad", Media((), ("Dexter",), (Episode(1, 1),)), True),
        ("Dexter", Media((), ("Dexter",), (Episode(1, 1),)), True),
        ("South.Park.The.Complete.S08.720p", Media((), ("South Park",), (Episode(8, 1),)), True),
        ("Dragon.Ball.Full.Series.DVDRip", Media((), ("Dragon Ball",), (Episode(1, 1),)), True),
        ("Dragon.Ball.Z.S01.1080p", Media((), ("Dragon Ball",), (Episode(1, 1),)), False),
        ("Jóbarátok - A teljes sorozat", Media((), ("Jóbarátok",), (Episode(1, 1),)), True),
        ("Star.Wars.The.Bad.Batch.S01", Media((), ("Star Wars",), (Episode(1, 1),)), False),
        ("[Group] One Piece - 892 [1080p]", Media((), ("One Piece",), (Episode(21, 1),)), True),
        ("Totál.szívás.Breaking.Bad.S01", Media((), ("Breaking Bad",), (Episode(1, 1),)), True),
        ("Breaking Bad (Totál szívás) S01", Media((), ("Breaking Bad",), (Episode(1, 1),)), True),
        ("Shameless (US) S01", Media((), ("Shameless (US)",), (Episode(1, 1),)), True),
        ("Formula.1.Abu.Dhabi.GP.2026", Media((), ("Formula 1",), (Episode(2026, 124),)), True),
        (
            "Formula1.2026.12.06.Abu.Dhabi.Futam.HDTV.720p.x264.Hun-BLG",
            Media(("tt6758316",), ("Formula 1",), (Episode(2026, 124),)),
            True,
        ),
        ("Valami.mas", Media((), ()), False),
    ],
)
def test_torrent_has_to_be_about_the_title(name, media, expected):
    assert is_about(name, media) is expected


def test_formula1_episodes_are_found_across_both_imdb_ids_and_naming_styles(run_server, ncore, catalogs):
    videos = [
        {"season": 2026, "episode": 1, "name": "Las Vegas (Qualifying)", "released": "2026-11-20T13:00:00Z"},
        {"season": 2026, "episode": 2, "name": "Las Vegas (Race)", "released": "2026-11-21T13:00:00Z"},
        {"season": 2026, "episode": 3, "name": "Abu Dhabi (Qualifying)", "released": "2026-12-05T13:00:00Z"},
        {"season": 2026, "episode": 4, "name": "Abu Dhabi (Race)", "released": "2026-12-06T13:00:00Z"},
    ]
    catalogs.answers["v3-cinemeta.strem.io/meta/series/tt6758316.json"] = {
        "meta": {"name": "Formula 1", "releaseInfo": "1950-", "videos": videos}
    }
    ncore.add(
        "1",
        torrent_file(
            "Formula1.2026.11.22.Las.Vegas.Futam.HDTV.720p.x264.Hun-BLG",
            ["Formula1.2026.11.22.Las.Vegas.Futam.HDTV.720p.x264.Hun-BLG.mkv"],
        ),
        imdb_id="tt1540109",
    )
    ncore.add(
        "2",
        torrent_file(
            "Formula1.2026.R01.Las.Vegas.Verseny.HDTV.HUN.1080i.H.264-JVC",
            ["jvc-f1.2026.r01.ver.hdtv.1080i.mkv"],
        ),
        imdb_id="tt6758316",
    )
    ncore.add(
        "3",
        torrent_file(
            "Formula1.2026.R01.Las.Vegas.Idomero.HDTV.HUN.1080i.H.264-JVC",
            ["jvc-f1.2026.r01.ido.hdtv.1080i.mkv"],
        ),
        imdb_id="tt6758316",
    )
    ncore.add(
        "4",
        torrent_file(
            "Formula1.2026.12.06.Abu.Dhabi.Futam.HDTV.720p.x264.Hun-BLG",
            ["Formula1.2026.12.06.Abu.Dhabi.Futam.HDTV.720p.x264.Hun-BLG.mkv"],
        ),
        imdb_id="tt1540109",
    )
    with run_server() as server:
        vegas_race = sorted(names(server.streams("series", "tt6758316:2026:2")))
        assert vegas_race == [
            "Formula1.2026.11.22.Las.Vegas.Futam.HDTV.720p.x264.Hun-BLG.mkv",
            "jvc-f1.2026.r01.ver.hdtv.1080i.mkv",
        ]
        vegas_quali = names(server.streams("series", "tt6758316:2026:1"))
        assert vegas_quali == ["jvc-f1.2026.r01.ido.hdtv.1080i.mkv"]
        abu_dhabi_race = names(server.streams("series", "tt6758316:2026:4"))
        assert abu_dhabi_race == ["Formula1.2026.12.06.Abu.Dhabi.Futam.HDTV.720p.x264.Hun-BLG.mkv"]


def test_race_is_found_by_the_number_of_the_season_and_the_round(run_server, ncore, catalogs, caplog):
    """The catalogue of the player may count the seasons from the first one, and only the races."""
    caplog.set_level("INFO")
    videos = [
        {"season": 2025, "episode": 1, "name": "Austria (Race)", "released": "2025-06-29T13:00:00Z"},
        {"season": 2026, "episode": 1, "name": "Austria (Qualifying)", "released": "2026-06-27T13:00:00Z"},
        {"season": 2026, "episode": 2, "name": "Austria (Race)", "released": "2026-06-28T13:00:00Z"},
    ]
    catalogs.answers["v3-cinemeta.strem.io/meta/series/tt6758316.json"] = {
        "meta": {"name": "Formula 1", "videos": videos}
    }
    uploads = [
        "Formula1.2026.06.28.Osztrak.Nagydij.Futam.Hun-BLG",
        "Formula1.2026.06.27.Osztrak.Nagydij.Idomero.Hun-BLG",
        "Formula1.2025.R01.Osztrak.Nagydij.Verseny.Hun-JVC",
    ]
    for number, name in enumerate(uploads):
        ncore.add(str(number), torrent_file(name, [f"{name}.mkv"]), imdb_id="tt6758316")
    with run_server() as server:
        assert names(server.streams("series", "tt6758316:2:1")) == [f"{uploads[0]}.mkv"]
    assert "rész: 2026x2, 2x1; részcím: Austria (Race)" in caplog.text


def test_special_is_not_replaced_by_an_ordinary_episode(run_server, ncore):
    both = ["Season 1/Sorozat.S01E05.mkv", "Specials/Sorozat.S00E05.mkv"]
    ncore.add("1", torrent_file("Sorozat.COMPLETE", both), imdb_id=SHOW)
    ncore.add("2", torrent_file("Sorozat.S01", both[:1]), imdb_id=SHOW)
    with run_server() as server:
        assert names(server.streams("series", f"{SHOW}:0:5")) == ["Sorozat.S00E05.mkv"]
        assert names(server.streams("series", f"{SHOW}:1:5")) == ["Sorozat.S01E05.mkv"] * 2


def test_series_with_a_longer_title_is_not_offered(run_server, ncore, catalogs):
    catalogs.cinemeta(SHOW, "Dexter", seasons={1: 12})
    ncore.add("1", torrent_file("Dexter.Original.Sin.S01", ["Dexter.Original.Sin.S01E01.mkv"]), imdb_id=None)
    with run_server() as server:
        assert names(server.streams("series", f"{SHOW}:1:1")) == []
        ncore.add("2", torrent_file("Dexter.S01.720p", ["Dexter.S01E01.mkv"]), imdb_id=None)
    with run_server() as server:
        assert names(server.streams("series", f"{SHOW}:1:1")) == ["Dexter.S01E01.mkv"]


def test_every_episode_of_a_long_series_is_found(run_server, ncore, catalogs):
    catalogs.cinemeta(SHOW, "Sorozat", seasons={1: 60, 2: 1})
    for episode in range(1, 61):  # the later ones have more seeders, and the tracker lists those first
        name = f"Sorozat.S01E{61 - episode:02}.1080p"
        ncore.add(str(episode), torrent_file(name, [f"{name}.mkv"]), imdb_id=SHOW, seeders=100 - episode)
    ncore.add("61", torrent_file("Sorozat.S01.720p", ["Sorozat.S01E05.720p.mkv"]), imdb_id=SHOW, seeders=1)
    with run_server() as server:
        assert names(server.streams("series", f"{SHOW}:1:20")) == ["Sorozat.S01E20.1080p.mkv"]
        both = ["Sorozat.S01E05.1080p.mkv", "Sorozat.S01E05.720p.mkv"]
        assert names(server.streams("series", f"{SHOW}:1:5")) == both
