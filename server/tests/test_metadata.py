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
