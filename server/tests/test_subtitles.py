"""Subtitles: finding, labelling, converting and serving them."""

from collections.abc import AsyncGenerator
from urllib.parse import quote

import pytest

from hunsource.areas.discovery import Quality, Source, Subtitle
from hunsource.areas.discovery._picking import pick_file
from hunsource.areas.discovery._subtitles import find_subtitles
from hunsource.areas.engine import TorrentFile
from hunsource.areas.metadata import Media
from hunsource.areas.subtitles._ass import TooLargeError, ass_to_vtt
from hunsource.areas.subtitles._offers import offers
from tests.builders import episode, torrent
from tests.swarm import PIECE, Swarm

MOVIE = "tt1234567"
NUVIO = {"User-Agent": "Nuvio/1.2 (Android)"}


# --- which files belong to the video ---

NORAGAMI = torrent(
    "Noragami Aragoto S02",
    "Noragami Aragoto/Noragami Aragoto - 01 [1080p].mkv",
    "Noragami Aragoto/Noragami Aragoto - 02 [1080p].mkv",
    "Noragami Aragoto/Noragami Aragoto - 01 [1080p].ass",
    "Noragami Aragoto/Noragami Aragoto - 02 [1080p].hun.forced.ass",
    "Noragami Aragoto/Noragami Aragoto - 02 [1080p].hun.ass",
    "Noragami Aragoto/Noragami Aragoto - 02 [1080p].eng.ass",
    "Noragami Aragoto/Extras/01.ass",
)
SEASONS = torrent(
    "Sorozat S01-S02",
    "S01/Sorozat.S01E01.1080p.mkv",
    "S02/Sorozat.S02E01.1080p.mkv",
    "S01/Feliratok/01.srt",
    "S02/Feliratok/01.srt",
    "S02/Feliratok/English/01.srt",
)


@pytest.mark.parametrize(
    ("pack", "media", "expected"),
    [
        (torrent("Film", "film.mkv", "sample/sample.mkv", "Subs/barmi.srt"), Media(("tt1",)), ["barmi.srt"]),
        (torrent("Film", "film.mkv", "film.srt", "Extras/werkfilm.srt"), Media(("tt1",)), ["film.srt"]),
        (  # a sample with the name of the movie
            torrent(
                "Film.2024.HUN-CSAPAT",
                *("Sample/Film.2024.HUN-CSAPAT.mkv", "Film.2024.HUN-CSAPAT.mkv"),
                *("Sub/Film.2024.hun-CSAPAT.srt", "Film.2024.hunforced-CSAPAT.srt"),
            ),
            Media(("tt1",)),
            ["Sub/Film.2024.hun-CSAPAT.srt", "Film.2024.hunforced-CSAPAT.srt"],
        ),
        # several movies, and only the name tells what belongs together
        (torrent("Filmek", "A.mkv", "B.mkv", "A.hun.srt", "B.hun.srt"), Media(("tt1",)), ["B.hun.srt"]),
        (torrent("Filmek", "A.mkv", "B.mkv", "Subs/barmi.srt"), Media(("tt1",)), []),
        (NORAGAMI, episode(2, 1), ["01 [1080p].ass"]),
        (NORAGAMI, episode(2, 2), ["02 [1080p].hun.ass", "02 [1080p].hun.forced.ass"]),
        (SEASONS, episode(1, 1), ["S01/Feliratok/01.srt"]),
        (SEASONS, episode(2, 1), ["S02/Feliratok/01.srt"]),
        (torrent("AoT", "AoT - HunSub - 01.mkv", "AoT - HunSub - 02.mkv", "AoT - 02.ass"), episode(1, 1), []),
        (
            torrent("AoT", "AoT - HunSub - 01.mkv", "AoT - HunSub - 02.mkv", "AoT - 02.ass"),
            episode(1, 2),
            ["02.ass"],
        ),
        (torrent("Sorozat.S01E01", "a.mkv", "Subs/barmi.srt"), episode(1, 1), ["barmi.srt"]),
        (torrent("S", "S - 1.mkv", "S - 10.mkv", "S - 10.srt"), episode(1, 1), []),
    ],
)
def test_files_of_the_episode(pack, media, expected):
    video = pick_file(pack, media)
    assert video is not None
    found = [subtitle.file.path for subtitle in find_subtitles(pack, video, media, assume_hungarian=True)]
    assert len(found) == len(expected)
    assert all(path.endswith(end) for path, end in zip(found, expected, strict=True))


@pytest.mark.parametrize(
    ("path", "hungarian"),
    [
        ("Noragami.hun.ass", True),
        ("Noragami [HunSub].ass", True),
        ("Noragami.hu.srt", True),
        ("Noragami.eng.srt", False),
        ("ep01.en.srt", False),
        ("ep01.de.srt", False),
        ("Film.ger.srt", False),
        # The file's own name counts more than the folder of a Hungarian release, and the nearest folder most.
        ("Movie.HUN.1080p/Subs/English.srt", False),
        ("Movie.HUN.1080p/Subs/English/01.srt", False),
        ("Movie.ENG/Subs/hun/01.srt", True),
        # Without a language it depends on the tracker. Short words of a title are not languages.
        ("01.ass", None),
        ("Kaland es Mas - 01.srt", None),
        ("Film de jo - 01.srt", None),
    ],
)
def test_language(path, hungarian):
    pack = torrent("Valami", "video.mkv", path)
    for assumed in (True, False):
        found = find_subtitles(pack, pack.files[0], episode(1, 1), assume_hungarian=assumed)
        assert bool(found) is (assumed if hungarian is None else hungarian)


# --- what the player offers ---


def source(tracker: str, *subtitles: str, forced: tuple[str, ...] = ()) -> Source:
    video = TorrentFile(0, "video.mkv", 1000, 0)
    files = [TorrentFile(i + 1, path, 10, 0) for i, path in enumerate(subtitles)]
    found = tuple(Subtitle(file, file.path in forced) for file in files)
    return Source(tracker, "1", (tracker,), tracker, video, 5, Quality(1080, False, None), found)


def labels(*args, **kwargs) -> list[tuple[str, str]]:
    return [(offer.label, offer.file_name) for offer in offers(*args, **kwargs)]


def test_own_subtitles_are_numbered_and_styled_ones_offered_twice():
    own = source("nCore", "a.srt", "b.ass", "c.srt", forced=("c.srt",))
    assert labels(own, [own], None) == [
        ("Mellékelt", "a.srt"),
        ("Mellékelt 2 (konvertált)", "b.vtt"),
        ("Mellékelt 2", "b.ass"),
        ("Mellékelt (Forced)", "c.srt"),
    ]


def test_borrowing_names_the_source_and_can_be_forbidden():
    video, strict, lender = source("a"), source("Majomparádé", "x.srt"), source("nCore", "y.srt")
    everyone = [video, strict, lender]
    assert labels(video, everyone, None) == []
    assert labels(video, everyone, lambda s: s is not strict) == [("Másik forrásból - nCore", "y.srt")]
    assert labels(video, everyone, lambda s: s is not video) == []
    assert labels(lender, everyone, lambda _: True) == [("Mellékelt", "y.srt")]


# --- ASS to WebVTT ---


def ass(*dialogues: str) -> str:
    return "[Script Info]\nTitle: x\n\n[Events]\nFormat: ...\n" + "".join(
        f"Dialogue: {d}\n" for d in dialogues
    )


async def convert(content: bytes, *, chunk: int = 7, max_chars: int = 10_000) -> str:
    async def chunks() -> AsyncGenerator[bytes]:
        for start in range(0, len(content), chunk):
            yield content[start : start + chunk]

    return await ass_to_vtt(chunks, max_chars)


@pytest.mark.anyio
@pytest.mark.parametrize("encoding", ["utf-8", "utf-8-sig", "cp1250", "utf-16"])
@pytest.mark.parametrize("chunk", [1, 7, 10_000])
async def test_every_usual_encoding_can_be_converted(encoding, chunk):
    content = ass("0,0:00:01.00,0:00:02.00,Default,,0,0,0,,Árvíztűrő").encode(encoding)
    assert "Árvíztűrő" in await convert(content, chunk=chunk)


@pytest.mark.anyio
@pytest.mark.parametrize(
    ("text", "expected"),
    [
        (r"{\pos(192,200)}Szia,\hez egy teszt!\NMásodik sor.", "Szia, ez egy teszt!\nMásodik sor."),
        (r"Első\N\NMásodik", "Első\nMásodik"),  # an empty line would end the cue
        (r"a < b & c --> d", "a &lt; b &amp; c --&gt; d"),
        (r"vesszők, a szövegben, maradnak", "vesszők, a szövegben, maradnak"),
        (r"{\an7\pos(0,0)\p1}m 0 0 l 100 0{\p0}Szöveg", "Szöveg"),
        (r"{\p1}m 0 0 l 100 0", None),
        (r"{\pbo3}Nem rajz", "Nem rajz"),
    ],
)
async def test_text_of_a_cue(text, expected):
    result = await convert(ass(f"0,0:01:23.45,0:01:27.8,Default,,0,0,0,,{text}").encode())
    cue = f"\n00:01:23.450 --> 00:01:27.800\n{expected}\n" if expected else ""
    assert result == f"WEBVTT\n{cue}"


@pytest.mark.anyio
async def test_layers_and_frames_of_a_sign_become_one_cue_in_order():
    content = ass(
        "0,0:00:09.00,0:00:10.00,D,,0,0,0,,Utolsó",
        "0,0:00:01.00,0:00:01.50,D,,0,0,0,,Tábla",
        "1,0:00:01.00,0:00:01.50,D,,0,0,0,,Tábla",
        "0,0:00:01.50,0:00:02.00,D,,0,0,0,,Tábla",
        "0,0:00:05.00,0:00:06.00,D,,0,0,0,,Tábla",
    )
    lines = [line for line in (await convert(content.encode())).splitlines() if "-->" in line]
    assert lines == [
        "00:00:01.000 --> 00:00:02.000",
        "00:00:05.000 --> 00:00:06.000",
        "00:00:09.000 --> 00:00:10.000",
    ]


def karaoke(*pieces: tuple[str, str, str, str], style: str = "Dal") -> list[str]:
    """(start, end, tags, text) for each word, syllable or letter."""
    return [f"0,0:00:{a},0:00:{b},{style},,0,0,0,fx,{{{tags}}}{text}" for a, b, tags, text in pieces]


async def song(*dialogues: str) -> list[str]:
    cues = (await convert(ass(*dialogues).encode())).split("\n\n")[1:]
    return [cue.strip().replace("\n", " ").replace("00:00:", "") for cue in cues]


@pytest.mark.anyio
async def test_words_of_a_song_become_lines():
    words = (("Mintha", 1459), ("a", 1554), ("hangunk", 1666))
    lines = karaoke(
        *[("01.00", "01.40", rf"\pos({x},1033)\clip(1,2,3,4)", word) for word, x in words],
        *[("01.40", "05.00", rf"\pos({x},1033)", word) for word, x in words],
        # It comes in while the previous line is going out, and starts at the same place.
        ("04.80", "09.00", r"\pos(1459,1033)", "Egészen"),
        ("04.80", "09.00", r"\pos(1571,1033)", "a"),
        ("01.00", "05.00", r"\pos(1459,47)", "aa"),
    )
    assert await song(*lines, "0,0:00:01.50,0:00:03.00,D,,0,0,0,,Beszéd") == [
        "01.000 --> 05.000 Mintha a hangunk",
        "01.000 --> 05.000 aa",
        "01.500 --> 03.000 Beszéd",
        "04.800 --> 09.000 Egészen a",
    ]


@pytest.mark.anyio
async def test_letters_of_a_song_become_words():
    """Their real places, from the subtitles of a movie. They fly in from anywhere."""
    text = "Aszélbúslakodón"
    places = (370, 400, 417, 435, 451, 477, 497, 516, 530, 545, 564, 584, 605, 625, 646)
    letters = [
        (f"01.{10 + n}", "06.00", rf"\move({n * 37 % 500},{n},{x},1040,0,500.5)", letter)
        for n, (letter, x) in enumerate(zip(text, places, strict=True))
    ]
    assert await song(*karaoke(*letters)) == ["01.100 --> 06.000 A szél búslakodón"]


@pytest.mark.anyio
async def test_shaking_pieces_and_their_trail_do_not_cover_the_screen():
    """Without a mark in the effect field, and with an event for every frame."""
    frames = [
        f"0,0:00:01.{n * 4:02},0:00:01.{n * 4 + 4:02},Dal,,0,0,0,,{{\\pos({x + n % 3},{47 - n % 2})}}{word}"
        for n in range(20)
        for word, x in (("Go", 700), ("on", 760))
    ]
    trail = [
        f"0,0:00:01.{n * 4:02},0:00:01.{n * 4 + 4:02},Dal,,0,0,0,,{{\\pos({700 + n * 20},{90 + n * 20})}}Go"
        for n in range(20)
    ]
    assert await song(*frames, *trail) == ["01.000 --> 01.800 Go on"]


@pytest.mark.anyio
async def test_signs_at_different_heights_stay_apart():
    signs = [
        f"0,0:00:01.00,0:00:02.00,S,,0,0,0,,{{\\pos(100,{y})}}{word}"
        for word, y in (("Klub", 50), ("Zárva", 90))
    ]
    assert await song(*signs) == ["01.000 --> 02.000 Klub", "01.000 --> 02.000 Zárva"]


@pytest.mark.anyio
async def test_effect_without_a_place_is_an_ordinary_line():
    assert await song(*karaoke(("01.00", "02.00", r"\k20", "Egész sor"))) == ["01.000 --> 02.000 Egész sor"]


@pytest.mark.anyio
@pytest.mark.parametrize("encoding", ["utf-8", "utf-8-sig", "cp1250"])
@pytest.mark.parametrize("chunk", [1, 100_000])
async def test_accents_survive_any_encoding_and_chunk_size(encoding, chunk):
    content = ass("0,0:00:01.00,0:00:02.00,D,,0,0,0,,Árvíztűrő tükörfúrógép")
    assert "Árvíztűrő tükörfúrógép" in await convert(content.encode(encoding), chunk=chunk)


@pytest.mark.anyio
async def test_result_is_limited():
    content = ass(*(f"0,0:00:01.00,0:00:02.00,D,,0,0,0,,Sor {n}" for n in range(100)))
    with pytest.raises(TooLargeError):
        await convert(content.encode(), max_chars=200)


# --- from the player to the torrent and back ---

VIDEO = "Film.2024.1080p.mkv"
STYLED = ass("0,0:00:01.00,0:00:02.00,D,,0,0,0,,Üdvözöllek")


@pytest.fixture
def movie(tmp_path, ncore):
    files = {
        VIDEO: 10 * PIECE,
        "Film.2024.1080p.hun.srt": "1\n00:00:01,000 --> 00:00:02,000\nÁrvíztűrő\n".encode("cp1250"),
        "Subs/Film & más.ass": STYLED.encode(),
    }
    with Swarm(tmp_path / "seed", "Film.2024.1080p", files) as swarm:
        ncore.add("100", swarm.torrent, imdb_id=MOVIE, category="hd_hun")
        yield swarm


CUE = "1\n00:00:01,000 --> 00:00:02,000\nÁrvíztűrő\n\n2\n00:00:03,000 --> 00:00:04,000\n"


@pytest.mark.parametrize("encoding", ["utf-8", "utf-8-sig", "cp1250", "utf-16"])
def test_text_arrives_as_utf_8(run_server, ncore, tmp_path, encoding):
    text = "1\n00:00:01,000 --> 00:00:02,000\nÁrvíztűrő\n"
    files = {VIDEO: PIECE, "Film.2024.1080p.hun.srt": text.encode(encoding)}
    with Swarm(tmp_path / "seed", "Film.2024.1080p", files) as swarm:
        ncore.add("100", swarm.torrent, imdb_id=MOVIE)
        with run_server() as server:
            (stream,) = server.streams("movie", MOVIE)
            assert server.client.get(server.local(stream["subtitles"][0]["url"])).content == text.encode()


@pytest.mark.parametrize("encoding", ["utf-16-le", "utf-16-be"])
@pytest.mark.parametrize(
    ("damage", "expected"),
    [
        (lambda rest, _: rest[:-1], f"{CUE}Tükörfúrógé\ufffd"),
        (lambda rest, half: half + rest, f"{CUE}\ufffdTükörfúrógép"),
        (lambda rest, _: rest[1:], CUE),
    ],
    ids=["cut off", "half of a pair", "lost byte"],
)
def test_damaged_utf_16_stays_readable(run_server, ncore, tmp_path, encoding, damage, expected):
    """At least up to the damage: after a lost byte the rest means something else."""
    half = "\ud83c".encode(encoding, "surrogatepass")  # two of these stand for one character
    content = f"\ufeff{CUE}".encode(encoding) + damage("Tükörfúrógép".encode(encoding), half)
    files = {VIDEO: PIECE, "Film.2024.1080p.hun.srt": content}
    with Swarm(tmp_path / "seed", "Film.2024.1080p", files) as swarm:
        ncore.add("100", swarm.torrent, imdb_id=MOVIE)
        with run_server() as server:
            (stream,) = server.streams("movie", MOVIE)
            text = server.client.get(server.local(stream["subtitles"][0]["url"])).content.decode()
            assert text.startswith(expected)
            assert "\x00" not in text  # what every second byte would be in the wrong encoding


def test_subtitles_can_be_played(run_server, movie):
    with run_server() as server:
        (stream,) = server.streams("movie", MOVIE)
        assert "💬 Magyar" in stream["description"]
        offered = {subtitle["label"]: subtitle for subtitle in stream["subtitles"]}
        assert list(offered) == ["Mellékelt", "Mellékelt 2 (konvertált)", "Mellékelt 2"]

        srt = server.client.get(server.local(offered["Mellékelt"]["url"]))
        assert "Árvíztűrő" in srt.content.decode("utf-8")  # it was Windows-1250
        converted = server.client.get(server.local(offered["Mellékelt 2 (konvertált)"]["url"]))
        assert converted.headers["content-type"].startswith("text/vtt")
        assert converted.text == "WEBVTT\n\n00:00:01.000 --> 00:00:02.000\nÜdvözöllek\n"
        original = server.client.get(server.local(offered["Mellékelt 2"]["url"]))
        assert original.text == STYLED

        assert movie.uploaded <= 2 * PIECE  # the video itself is not downloaded
        head = server.client.head(server.local(offered["Mellékelt"]["url"]))
        assert (head.status_code, head.content) == (200, b"")


def test_only_subtitles_can_be_asked_for_as_subtitles(run_server, movie):
    with run_server() as server:
        (stream,) = server.streams("movie", MOVIE)
        wrong = server.path(stream).replace("/stream/", "/subtitles/") + "/film.vtt"
        assert server.client.get(wrong).status_code == 400
        assert movie.uploaded == 0


def test_nuvio_gets_the_styled_version_first_with_the_address_as_identifier(run_server, movie):
    with run_server() as server:
        for agent, first, id_is_url in [
            (NUVIO, "Mellékelt 2", True),
            ({}, "Mellékelt 2 (konvertált)", False),
        ]:
            (stream,) = server.streams("movie", MOVIE, headers=agent)
            assert [subtitle["label"] for subtitle in stream["subtitles"]][1] == first
            assert all((s["id"] == s["url"]) is id_is_url for s in stream["subtitles"])
            assert id_is_url or all(server.api_key not in s["id"] for s in stream["subtitles"])


@pytest.fixture
def two_releases(tmp_path, ncore):
    files = {"a.1080p.mkv": 3 * PIECE, "a.srt": 10}
    with (
        Swarm(tmp_path / "seed1", "A.Film.1080p", files) as first,
        Swarm(tmp_path / "seed2", "B.Film.720p", {"b & c.720p.mkv": 2 * PIECE, "b.srt": 10}) as second,
        Swarm(tmp_path / "seed3", "C.Film.480p", {"c.480p.mkv": PIECE}) as bare,
    ):
        for number, swarm in enumerate((first, second, bare), 1):
            ncore.add(str(number), swarm.torrent, imdb_id=MOVIE)
        yield


def asked(server, extra: str = "") -> list[str]:
    response = server.client.get(f"/api/{server.api_key}/stremio/subtitles/movie/{MOVIE}{extra}.json")
    assert response.status_code == 200, response.text
    return [subtitle["id"] for subtitle in response.json()["subtitles"]]


def test_subtitles_always_belong_to_the_played_torrent(run_server, two_releases):
    with run_server() as server:
        streams = {stream["behaviorHints"]["filename"]: stream for stream in server.streams("movie", MOVIE)}
        assert asked(server) == []  # nothing is playing, so any answer would be a guess
        assert asked(server, f"/filename={quote('b & c.720p.mkv', safe='')}&videoSize={2 * PIECE}") == [
            "2-1-srt"
        ]
        assert asked(server, "/videoSize=5") == []
        # Nuvio does not tell what it plays, but the server knows.
        for name, expected in [
            ("a.1080p.mkv", ["1-1-srt"]),
            ("b & c.720p.mkv", ["2-1-srt"]),
            ("c.480p.mkv", []),
        ]:
            server.client.head(server.path(streams[name]))
            assert asked(server) == expected


def test_player_cannot_start_other_torrents_for_their_subtitles(run_server, two_releases, monkeypatch):
    """Nuvio on TVs asks for the subtitles of every source if the played one has none."""
    monkeypatch.setattr("hunsource.areas.playback._service._WAIT_FOR_SWITCH_SECONDS", 0.1)

    def torrents(server) -> int:
        return len(server.services.engine.torrents())

    with run_server() as server:
        streams = {stream["behaviorHints"]["filename"]: stream for stream in server.streams("movie", MOVIE)}
        urls = [
            server.local(streams[name]["subtitles"][0]["url"]) for name in ("a.1080p.mkv", "b & c.720p.mkv")
        ]
        assert server.client.get(server.path(streams["c.480p.mkv"])).status_code == 200
        assert [server.client.get(url).status_code for url in urls] == [403, 403]
        assert torrents(server) == 1
        # Switching to another source is not a mistake.
        server.client.head(server.path(streams["a.1080p.mkv"]))
        assert [server.client.get(url).status_code for url in urls] == [200, 403]
        server.prefer(borrow_subtitles=True)
        assert server.client.get(urls[1]).status_code == 200


def test_only_what_is_being_played_blocks_other_subtitles(run_server, two_releases, monkeypatch):
    monkeypatch.setattr("hunsource.areas.playback._service._WAIT_FOR_SWITCH_SECONDS", 0.1)
    with run_server() as server:
        streams = {stream["behaviorHints"]["filename"]: stream for stream in server.streams("movie", MOVIE)}
        subtitle = server.local(streams["a.1080p.mkv"]["subtitles"][0]["url"])
        assert server.client.get(server.path(streams["c.480p.mkv"])).status_code == 200
        monkeypatch.setattr("hunsource.areas.playback._history._JUST_STARTED_SECONDS", -1)
        history = server.services.playback._history
        (viewing,) = history._viewings
        # A player with a full buffer asks for nothing, but keeps its connection.
        history.connected(viewing, 1)
        assert server.client.get(subtitle).status_code == 403
        # After it was stopped, an external player may get the subtitle of the next video first.
        history.connected(viewing, -1)
        assert server.client.get(subtitle).status_code == 200


def test_borrowing_has_to_be_turned_on(run_server, two_releases, monkeypatch):
    def offered(server) -> list[str]:
        bare = next(s for s in server.streams("movie", MOVIE) if "c.480p" in s["behaviorHints"]["filename"])
        return [subtitle["label"] for subtitle in bare["subtitles"]]

    with run_server() as server:
        assert offered(server) == []
        server.prefer(borrow_subtitles=True)
        assert offered(server) == ["Másik forrásból - nCore"]
    # Borrowing would download the whole lender here.
    monkeypatch.setattr("hunsource.areas.discovery.trackers.ncore.Ncore.needs_whole_torrent", True)
    with run_server() as server:
        assert offered(server) == []
