from datetime import date

import httpx2 as httpx
import pytest

from hunsource.areas.metadata import Entry, Episode, Media, MediaId, Metadata
from hunsource.core.db import Database
from hunsource.core.errors import NotFound
from hunsource.core.settings import SettingsStore

pytestmark = pytest.mark.anyio


@pytest.fixture
async def metadata(catalogs, tmp_path):
    db = Database(tmp_path / "x.db")
    db.prepare()
    metadata = Metadata(SettingsStore(db), httpx.MockTransport(catalogs.handle))
    await metadata.set_tmdb_key("kulcs")
    catalogs.requests.clear()
    yield metadata
    await metadata.close()
    db.close()


async def test_imdb_identifier_needs_no_request(metadata, catalogs):
    assert await metadata.identify(MediaId("imdb", "tt1234567")) == Media(("tt1234567",))
    assert catalogs.requests == []


async def test_series_with_two_imdb_entries_is_searched_under_both(metadata):
    media = await metadata.identify(MediaId("imdb", "tt0121220", 1, 1))
    assert media.imdb_ids == ("tt0121220", "tt0214341")


async def test_kitsu_episode_is_known_under_every_number(metadata, catalogs):
    video = {"id": "kitsu:1:2", "season": 1, "imdbSeason": 3, "imdbEpisode": 14, "absoluteEpisode": 51}
    catalogs.answers["anime-kitsu.strem.fun/meta/series/kitsu:1.json"] = {
        "meta": {"name": "Attack on Titan Season 3 Part 2", "imdb_id": "tt2560140", "videos": [video]}
    }
    catalogs.answers["kitsu.io/api/edge/anime/1?"] = {
        "data": {"attributes": {"canonicalTitle": "Shingeki no Kyojin Season 3 Part 2"}}
    }
    media = await metadata.identify(MediaId("kitsu", "1", episode=2))
    assert media.imdb_ids == ("tt2560140",)
    assert media.episodes == (Episode(3, 14), Episode(None, 51))
    assert media.entry == Entry(("Attack on Titan Season 3 Part 2", "Shingeki no Kyojin Season 3 Part 2"), 2)


async def test_kitsu_title_is_enough_if_there_is_no_imdb_entry(metadata, catalogs):
    catalogs.answers["kitsu.io/api/edge/anime/7"] = {
        "data": {
            "attributes": {"canonicalTitle": "Ritka Anime", "titles": {"en": "Rare Anime", "en_jp": None}}
        }
    }
    media = await metadata.identify(MediaId("kitsu", "7", episode=3))
    assert media == Media((), ("Ritka Anime", "Rare Anime"), (Episode(1, 3),))


async def test_mal_identifier_leads_to_kitsu_or_wikidata(metadata, catalogs):
    catalogs.answers["filter[external_id]=21"] = {"included": [{"type": "anime", "id": 12}]}
    catalogs.answers["meta/series/kitsu:12.json"] = {
        "meta": {"name": "One Piece", "imdb_id": "tt0388629", "videos": []}
    }
    assert (await metadata.identify(MediaId("mal", "21", episode=5))).imdb_ids == ("tt0388629",)

    catalogs.wikidata("P4086", "99", en="Something")
    assert (await metadata.identify(MediaId("mal", "99", episode=5))).titles == ("Something",)


async def test_tvdb_and_tmdb_identifiers(metadata, catalogs):
    catalogs.answers["lookup/shows?thetvdb=5"] = {"name": "Valaki", "externals": {"imdb": "tt0000005"}}
    assert (await metadata.identify(MediaId("tvdb", "5", 1, 2))).imdb_ids == ("tt0000005",)

    catalogs.wikidata("P12196", "6", imdb="tt0000006", hu="Egy film", en="A Movie")
    assert await metadata.identify(MediaId("tvdb", "6")) == Media(("tt0000006",), ("Egy film", "A Movie"))

    catalogs.answers["api.themoviedb.org/3/tv/7?"] = {
        "name": "A visszavágó",
        "external_ids": {"imdb_id": None},
    }
    assert (await metadata.identify(MediaId("tmdb", "7", 1, 3))).titles == ("A visszavágó",)


async def test_unknown_identifier_is_an_error_that_is_not_remembered(metadata, catalogs):
    with pytest.raises(NotFound):
        await metadata.identify(MediaId("tmdb", "8"))
    catalogs.wikidata("P4947", "8", imdb="tt0000008")
    assert (await metadata.identify(MediaId("tmdb", "8"))).imdb_ids == ("tt0000008",)


@pytest.mark.parametrize(
    ("seasons", "asked", "others"),
    [
        ({0: 8, 1: 25, 2: 12, 3: 22}, (1, 5), []),
        ({0: 8, 1: 25, 2: 12, 3: 22}, (3, 2), [Episode(None, 39)]),
        ({0: 8, 1: 25, 2: 12, 3: 22}, (9, 1), []),
        # Some catalogues have no season 1 and count from the beginning of the series.
        ({2: 12, 3: 22}, (1, 30), [Episode(3, 18)]),
        ({2: 12, 3: 22}, (1, 99), []),
        ({1: 500}, (1, 300), []),
    ],
)
async def test_numbers_are_converted_by_the_length_of_the_seasons(metadata, catalogs, seasons, asked, others):
    catalogs.cinemeta("tt1", "Sorozat", seasons=seasons)
    media = await metadata.add_numbers(await metadata.identify(MediaId("imdb", "tt1", *asked)))
    assert media.episodes == (Episode(*asked), *others)
    assert media.last_season == max(seasons)


async def test_for_anime_the_catalogue_of_anime_is_more_reliable_than_the_sum(metadata, catalogs):
    catalogs.cinemeta("tt2", "One Piece", seasons={1: 890, 21: 10}, genres=["Animation"])
    videos = [{"season": 21, "episode": number, "absoluteEpisode": 891 + number} for number in (1, 2)]
    catalogs.answers["anime-kitsu.strem.fun/meta/series/tt2.json"] = {"meta": {"videos": videos}}
    for number, absolute in ((1, 892), (2, 893), (3, 893)):  # the last one is only known from the sum
        media = await metadata.add_numbers(await metadata.identify(MediaId("imdb", "tt2", 21, number)))
        assert media.episodes == (Episode(21, number), Episode(None, absolute))
    assert len(catalogs.requests) == 2


async def test_number_given_by_the_catalogue_is_not_mixed_with_a_calculated_one(metadata, catalogs):
    catalogs.cinemeta("tt3", "One Piece", seasons={1: 890, 21: 10})
    media = Media(("tt3",), ("One Piece",), (Episode(21, 1), Episode(None, 892)))
    assert (await metadata.add_numbers(media)).episodes == media.episodes


async def test_catalogue_is_asked_once_for_every_episode_of_a_series(metadata, catalogs):
    catalogs.cinemeta("tt1", "Sorozat", seasons={1: 10, 2: 10}, releaseInfo="2010-2012")
    for number in (1, 2, 3):
        media = await metadata.add_numbers(await metadata.identify(MediaId("imdb", "tt1", 2, number)))
        media = await metadata.add_title(media)
        assert (media.titles, media.year) == (("Sorozat",), 2010)
    assert len(catalogs.requests) == 1


async def test_unavailable_catalogues_only_take_away_the_extras(metadata, catalogs):
    catalogs.answers[""] = 503
    media = await metadata.identify(MediaId("imdb", "tt1", 2, 3))
    assert await metadata.add_numbers(media) == media
    assert await metadata.add_title(media) == media


async def test_formula1_imdb_entries_are_aliased_together(metadata):
    media = await metadata.identify(MediaId("imdb", "tt6758316", 2026, 124))
    assert media.imdb_ids == ("tt6758316", "tt1540109")


async def test_year_seasons_extract_air_date_title_and_round_without_bogus_absolute_number(
    metadata, catalogs
):
    videos = [
        {"season": 2025, "episode": 1, "name": "Australia (Race)", "released": "2025-03-16T13:00:00.000Z"},
        {
            "season": 2026,
            "episode": 1,
            "name": "Bahrain Pre-Season Testing 1 - Day 1",
            "released": "2026-02-11T13:00:00.000Z",
        },
        {"season": 2026, "episode": 14, "name": "Australia (Race)", "released": "2026-03-08T13:00:00.000Z"},
        {"season": 2026, "episode": 18, "name": "China (Qualifying)", "released": "2026-03-14T13:00:00.000Z"},
        {"season": 2026, "episode": 19, "name": "China (Race)", "released": "2026-03-15T13:00:00.000Z"},
        {"season": 2026, "episode": 21, "name": "Japan (Practice 2)", "released": "2026-03-27T13:00:00.000Z"},
        {"season": 2026, "episode": 24, "name": "Japan (Race)", "released": "2026-03-29T13:00:00.000Z"},
    ]
    catalogs.answers["v3-cinemeta.strem.io/meta/series/tt6758316.json"] = {
        "meta": {"name": "Formula 1", "releaseInfo": "1950-", "videos": videos}
    }
    japan_fp2 = await metadata.add_numbers(await metadata.identify(MediaId("imdb", "tt6758316", 2026, 21)))
    assert japan_fp2.episodes == (Episode(2026, 21),)  # no cumulative absolute number
    assert japan_fp2.aired == date(2026, 3, 27)
    assert japan_fp2.episode_title == "Japan (Practice 2)"
    assert japan_fp2.round_number == 3

    testing = await metadata.add_numbers(await metadata.identify(MediaId("imdb", "tt6758316", 2026, 1)))
    assert testing.aired == date(2026, 2, 11)
    assert testing.round_number is None


async def test_cinemeta_late_night_utc_timestamps_use_broadcast_date(metadata, catalogs):
    videos = [
        {"season": 11, "episode": 117, "name": "Bruce Springsteen", "released": "2026-05-21T07:30:00.000Z"},
        {
            "season": 11,
            "episode": 118,
            "name": "A Goodbye Celebration",
            "released": "2026-05-22T07:30:00.000Z",
        },
        {"season": 11, "episode": 119, "name": "Date Only", "released": "2026-05-25T00:00:00.000Z"},
    ]
    catalogs.answers["v3-cinemeta.strem.io/meta/series/tt3697842.json"] = {
        "meta": {"name": "The Late Show with Stephen Colbert", "videos": videos}
    }
    finale = await metadata.add_numbers(await metadata.identify(MediaId("imdb", "tt3697842", 11, 118)))
    assert finale.aired == date(2026, 5, 21)
    date_only = await metadata.add_numbers(await metadata.identify(MediaId("imdb", "tt3697842", 11, 119)))
    assert date_only.aired == date(2026, 5, 25)


async def test_season_counted_from_the_first_year_is_the_year_itself(metadata, catalogs):
    """Some catalogues call 2026 season 77 of Formula 1, with one episode for each race."""
    videos = [
        {"season": 2025, "episode": 1, "name": "Australia (Race)", "released": "2025-03-16T04:00:00Z"},
        {"season": 2026, "episode": 1, "name": "Testing - Day 1", "released": "2026-02-11T07:00:00Z"},
        {"season": 2026, "episode": 2, "name": "Australia (Race)", "released": "2026-03-08T13:00:00Z"},
        {"season": 2026, "episode": 3, "name": "Austria (Qualifying)", "released": "2026-06-27T13:00:00Z"},
        {"season": 2026, "episode": 4, "name": "Austria (Race)", "released": "2026-06-28T13:00:00Z"},
    ]
    catalogs.answers["v3-cinemeta.strem.io/meta/series/tt6758316.json"] = {
        "meta": {"name": "Formula 1", "videos": videos}
    }
    race = await metadata.add_numbers(await metadata.identify(MediaId("imdb", "tt6758316", 2, 2)))
    assert race.episodes == (Episode(2026, 4), Episode(2, 2))
    assert (race.aired, race.round_number) == (date(2026, 6, 28), 2)
    assert race.episode_title == "Austria (Race)"
    for season, episode in ((2, 3), (3, 1)):  # no such race, no such year
        media = await metadata.add_numbers(
            await metadata.identify(MediaId("imdb", "tt6758316", season, episode))
        )
        assert media.episodes[0] == Episode(season, episode)
        assert media.aired is None


async def test_year_seasons_without_races_keep_the_number_of_the_episode(metadata, catalogs):
    videos = [
        {"season": year, "episode": 1, "name": "Stars", "released": f"{year}-02-11"} for year in (1957, 1958)
    ]
    catalogs.answers["v3-cinemeta.strem.io/meta/series/tt0133300.json"] = {
        "meta": {"name": "The Sky at Night", "videos": videos}
    }
    media = await metadata.add_numbers(await metadata.identify(MediaId("imdb", "tt0133300", 2, 1)))
    assert media.episodes == (Episode(1958, 1), Episode(2, 1))
    assert media.aired == date(1958, 2, 11)


async def test_rounds_are_known_for_every_motorsport(metadata, catalogs):
    titles = ["MotoGP Sprint Race", "Moto3 Race", "MotoGP Race", "MotoGP Highlights"]
    videos = [
        {"season": 2026, "episode": number, "name": f"{event} - {title}", "released": "2026-03-01"}
        for number, (event, title) in enumerate(
            ((event, title) for event in ("THAILAND - Buriram", "BRAZIL - Goiania") for title in titles), 1
        )
    ]
    catalogs.answers["v3-cinemeta.strem.io/meta/series/tt3622158.json"] = {
        "meta": {"name": "MotoGP", "videos": videos}
    }
    race = await metadata.add_numbers(await metadata.identify(MediaId("imdb", "tt3622158", 1, 2)))
    assert race.episodes[0] == Episode(2026, 7)
    assert (race.episode_title, race.round_number) == ("BRAZIL - Goiania - MotoGP Race", 2)


async def test_specials_are_not_taken_for_the_first_season(metadata, catalogs):
    catalogs.cinemeta("tt1", "Sorozat", seasons={1: 10, 2: 10})
    media = await metadata.add_numbers(await metadata.identify(MediaId("imdb", "tt1", 0, 5)))
    assert media.episodes == (Episode(0, 5),)


async def test_failure_of_the_anime_catalogue_does_not_last(metadata, catalogs):
    catalogs.cinemeta("tt2", "One Piece", seasons={1: 25, 2: 12}, genres=["Animation"])
    asked = MediaId("imdb", "tt2", 2, 1)
    catalogs.answers["anime-kitsu.strem.fun"] = 503
    media = await metadata.add_numbers(await metadata.identify(asked))
    assert media.episodes == (Episode(2, 1), Episode(None, 26))  # only the sum, which may be off by one
    videos = [{"season": 2, "episode": 1, "absoluteEpisode": 27}]
    catalogs.answers["anime-kitsu.strem.fun"] = {"meta": {"videos": videos}}
    media = await metadata.add_numbers(await metadata.identify(asked))
    assert media.episodes == (Episode(2, 1), Episode(None, 27))


async def test_anime_is_identified_again_after_a_failure(metadata, catalogs):
    asked = MediaId("kitsu", "1", episode=2)
    catalogs.answers["anime-kitsu.strem.fun"] = 503
    catalogs.answers["kitsu.io/api/edge/anime/1?"] = {"data": {"attributes": {"canonicalTitle": "Anime"}}}
    assert (await metadata.identify(asked)).imdb_ids == ()
    video = {"id": "kitsu:1:2", "season": 1, "imdbSeason": 3, "imdbEpisode": 14}
    catalogs.answers["anime-kitsu.strem.fun"] = {
        "meta": {"name": "Anime", "imdb_id": "tt1", "videos": [video]}
    }
    media = await metadata.identify(asked)
    assert (media.imdb_ids, media.episodes) == (("tt1",), (Episode(3, 14),))
    count = len(catalogs.requests)
    assert await metadata.identify(asked) == media
    assert len(catalogs.requests) == count  # a complete answer is kept


async def test_missing_anime_is_not_asked_for_again(metadata, catalogs):
    """The catalogue of anime knows nothing about most animated series, and that is an answer too."""
    catalogs.cinemeta("tt3", "Rajzfilm", seasons={1: 10, 2: 10}, genres=["Animation"])
    catalogs.answers["kitsu:5.json"] = {"meta": {"name": "Ritka", "videos": []}}  # it is not on IMDb
    for number in (1, 2, 3):
        await metadata.add_numbers(await metadata.identify(MediaId("imdb", "tt3", 2, number)))
        await metadata.identify(MediaId("kitsu", "5", episode=1))
    asked = [request for request in catalogs.requests if "anime-kitsu" in request]
    assert len(asked) == len(set(asked)) == 2


async def test_failure_of_any_catalogue_does_not_last(metadata, catalogs):
    asked = MediaId("kitsu", "5", episode=1)
    catalogs.answers["kitsu:5.json"] = {"meta": {"name": "Ritka", "videos": []}}
    catalogs.answers["api.tvmaze.com/singlesearch"] = 429
    assert (await metadata.identify(asked)).imdb_ids == ()
    catalogs.answers["api.tvmaze.com/singlesearch"] = {"externals": {"imdb": "tt5"}}
    assert (await metadata.identify(asked)).imdb_ids == ("tt5",)


async def test_anime_that_is_a_special_on_imdb(metadata, catalogs):
    """Kitsu lists it on its own, as season 1, but the season 1 of the series is something else."""
    ova = {"id": "kitsu:9:2", "season": 1, "episode": 2, "imdbSeason": 0, "imdbEpisode": 17}
    ordinary = {"season": 2, "episode": 1, "absoluteEpisode": 26}
    first = {"season": 1, "episode": 17, "absoluteEpisode": 17}
    catalogs.answers["kitsu:9.json"] = {"meta": {"name": "No Regrets", "imdb_id": "tt9", "videos": [ova]}}
    catalogs.answers["series/tt9.json"] = {"meta": {"videos": [first, ordinary, ova | {"kitsuEpisode": 2}]}}
    catalogs.cinemeta("tt9", "Attack on Titan", seasons={0: 20, 1: 25, 2: 12}, genres=["Animation"])
    media = await metadata.add_numbers(await metadata.identify(MediaId("kitsu", "9", episode=2)))
    assert media.episodes == (Episode(0, 17),)
    assert media.entry == Entry(("No Regrets",), 2)
    media = await metadata.add_numbers(await metadata.identify(MediaId("imdb", "tt9", 1, 17)))
    assert media.episodes == (Episode(1, 17),)
