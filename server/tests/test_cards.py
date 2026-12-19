"""What a result of the stream list looks like, made from the user's template."""

import contextlib
import time
from typing import Any

import pytest

from hunsource.areas.cards import PRESETS, Card, check, draw, fields, preview
from hunsource.areas.cards._fields import values_of
from hunsource.areas.cards._language import parse, render, unknown_names
from hunsource.areas.cards._release import read_release
from hunsource.areas.cards._samples import SAMPLES
from hunsource.core.errors import InvalidRequest
from tests.swarm import torrent_file

MOVIE = "tt1234567"
VALUES: dict[str, Any] = {
    "a.name": "Film.2024-GROUP",
    "a.size": 8_680_000_000,
    "a.seeds": 12,
    "a.zero": 0,
    "a.yes": True,
    "a.no": False,
    "a.tags": ["HDR", "DV"],
    "a.langs": ["Magyar", "Japán", "Klingon"],
    "a.none": None,
    "a.empty": [],
}


@pytest.mark.parametrize(
    ("template", "expected"),
    [
        # texts, fields
        ("Semmi {különös} {0} {", "Semmi {különös} {0} {"),
        ("{a.name} {A.Seeds} {a.zero} {a.yes} {a.tags}", "Film.2024-GROUP 12 0 true HDR, DV"),
        ("<{a.none}{a.empty}{a.unknown}>", "<>"),
        ("{ a.name :: upper }", "FILM.2024-GROUP"),
        ("{'kész'::upper}{\"!\"}", "KÉSZ!"),
        # modifiers of texts
        ("{a.name::replace('.', ' ')::lower::truncate(6)}", "film 2…"),
        ("{a.name::remove('Film','-GROUP')::trim('.')}", "2024"),
        ("{a.name::translate('0123456789','₀₁₂₃₄₅₆₇₈₉')::smallcaps}", "Fɪʟᴍ.₂₀₂₄-ɢʀᴏᴜᴘ".replace("F", "ꜰ")),
        ("{a.name::length} {a.name::reverse::slice(1)}", "15"),
        ("{'web-dl REMUX'::title}", "Web-dl Remux"),
        ("{a.name::replace('Film','Director's Cut')}", "Director's Cut.2024-GROUP"),
        # modifiers of lists
        ("{a.tags::sort::join(' | ')} {a.tags::reverse::first} {a.tags::last}", "DV | HDR DV DV"),
        ("{a.tags::replace('dv','HDR')::unique::join('+')}", "HDR"),
        ("{a.langs::languageEmoji::join('')}", "🇭🇺🇯🇵Klingon"),
        ("{a.langs::languageCode::smallcaps::slice(0,2)::join('·')}", "ʜᴜ·ᴊᴀ"),
        ("{a.langs::keep('magyar')} {a.langs::remove({a.langs})}{a.empty::length}", "Magyar 0"),
        # modifiers of numbers
        ("{a.size::bytes} {a.size::sbytes2} {a.size::rbytes}", "8.68 GB 8.08 GiB 9 GB"),
        ("{a.seeds::bytes} {a.zero::sbytes}", "12 B 0 B"),
        # missing values, and what does not fit the value
        ("{a.none::default('?')} {a.none::upper} {a.name::bytes} {a.seeds::upper}.", "?   ."),
        ("{a.name::replace('a')}{a.name::truncate('x')}", ""),
        # conditions
        ('{a.yes["i"||"n"]}{a.no["i"||"n"]}{a.none["i"||"n"]}', "in"),
        ('{a.none["i"||"n"||"?"]}{a.name["i"||"n"]}{a.no["i"]}', "?i"),
        ('{a.seeds::>5["sok"||"kevés"]} {a.seeds::<=5["sok"||"kevés"]}', "sok kevés"),
        (
            "{a.name::~film} {a.name::$FILM} {a.name::^x} {a.name::=film} {a.seeds::=12}",
            "true true false false true",
        ),
        ("{a.tags::~dv} {a.tags::$dv} {a.tags::^dv} {a.tags::in('x','hdr')}", "true false true true"),
        (
            "{a.none::exists::isfalse} {a.none::isfalse} {a.none::>0} {a.empty::length::=0}",
            "true false false true",
        ),
        ('{a.no::and::a.yes::or::a.seeds::>5["i"||"n"]}', "i"),  # from left to right
        ('{a.yes::xor::a.name::exists["i"||"n"]}', "n"),
        ('{a.yes["{a.no["x"||"{a.tags::join(" + ")}"]}!"||""]}', "HDR + DV!"),
        ('{a.yes["azt mondta: \\"igen\\""||""]}', 'azt mondta: "igen"'),
        # groups
        ("{?👥 {a.seeds} ?}{?📅 {a.none} ?}{?🔊 {a.empty::join(' ')} ?}vége", "👥 12 vége"),
        ("{?[{a.name}{? · {a.none}?}]?}", "[Film.2024-GROUP]"),
        ("{?{a.name::replace('Film.2024-GROUP','')}x?}{?{a.none::default('y')}?}", "xy"),
        ('{?{a.none::exists["i"||"n"]} {a.seeds}?}', "n 12"),
        # lines
        ("egy\n{a.none}\n  \n  kettő  ", "egy\n  kettő"),
        ('egy{a.none::exists::isfalse["{tools.removeLine}"||""]}\nkettő{tools.newLine}három', "kettő\nhárom"),
        ("{a.none} | egy{? | {a.none}?} | {a.none}", "egy"),
        ("{a.none} · a|b ·", "a|b"),
    ],
)
def test_template(template, expected):
    assert render(parse(template), VALUES) == expected


def test_track_lists_are_understood_even_though_nothing_is_known_about_tracks():
    template = (
        "{?{a.tracks::where('lang={user.languages}', '!forced')::exists::or::a.yes"
        "[\"{a.tracks::where('x')::each(\"{track.lang::languageCode::replace('ꜱ','s')}"
        '{track.title::~cc::or::track.sdh["CC"||""]}")::unique::join(\' · \')}ok"||""]}?}'
    )
    assert render(parse(template), VALUES) == "ok"
    assert unknown_names(parse(template), VALUES) == (["a.tracks"], [])


@pytest.mark.parametrize(
    ("template", "place", "problem"),
    [
        ('jó {a.b::exists["i"||"n"}', "}", "ide ez kell: ]"),
        ('{a.b::exists["i"||"n]}', "n]}", 'hiányzik a vége: "'),
        ("{a.b::replace('x)}", "'x)}", "hiányzik a vége: '"),
        ("{?{a.b} vége", "{a.b} vége", "hiányzik a vége: ?}"),
        ("{a.b", "{a.b", "ide ez kell: }"),
        ("{a.b::}", "}", "itt egy módosító nevének kell állnia"),
        ("{a.b::and::5}", "5}", "itt egy adat nevének kell állnia"),
        ("{a.b::join(x)}", "x)}", "hibás érték a zárójelben"),
        ("{?" * 50, "{?", "túl sok egymásba ágyazott rész"),
    ],
)
def test_error_tells_what_is_wrong_and_where(template, place, problem):
    with pytest.raises(InvalidRequest) as error:
        check(Card(name="", description=template))
    assert str(error.value).startswith(f"Hiba a sablonban, itt: „{place}")
    assert str(error.value).endswith(f"A hiba: {problem}.")


@pytest.mark.parametrize(
    "template",
    [
        "{a.name" + "::replace('F','FFFFFFFFFF')" * 350 + "}",
        " " * 9_990 + "x",
        '{a.b::exists["' * 600,
        "{a.b::in(" + "'x'," * 2_400 + ")}",
        "{a.name::~" + "x" * 9_900,
    ],
)
def test_no_template_can_keep_the_server_busy(template):
    started = time.monotonic()
    with contextlib.suppress(InvalidRequest):
        assert len(render(parse(template), VALUES)) <= 10_000
    assert time.monotonic() - started < 0.5


@pytest.mark.parametrize(
    ("file", "torrent", "expected"),
    [
        (
            "Egy.Film.2024.Extended.2160p.NF.WEB-DL.DDP5.1.H.265.HUN-CSAPAT.mkv",
            "",
            ("Egy Film", "2024", "CSAPAT", "Netflix", ("Extended",)),
        ),
        ("e01.mkv", "Sorozat.S02.1080p.WEB-DL.HUN-CSAPAT", ("Sorozat", None, "CSAPAT", None, ())),
        ("[Team] Egy Anime - 05v2 (1080p) [1A2B3C4D].mkv", "", ("Egy Anime", None, "Team", None, ())),
        (
            "Blade.Runner.2049.2017.1080p.BluRay.x264-ABC.mkv",
            "",
            ("Blade Runner 2049", "2017", "ABC", None, ()),
        ),
        ("2012.2009.720p.mkv", "", ("2012", "2009", None, None, ())),
        ("Mad.Max.1979.1080p.WEB-DL.mkv", "", ("Mad Max", "1979", None, None, ())),
        ("Mozi (2019).avi", "", ("Mozi", "2019", None, None, ())),
        # an episode is not a group
        ("Egy Anime - E029.mkv", "", ("Egy Anime", None, None, None, ())),
        ("Egy Anime 203-205.avi", "[Team] Egy Anime", ("Egy Anime 203-205", None, "Team", None, ())),
        # the abbreviated names of release groups
        (
            "csapat-ef.2023.720p.web.mkv",
            "Egy.Film.2023.720p-CSAPAT",
            ("Egy Film", "2023", "CSAPAT", None, ()),
        ),
    ],
)
def test_release_names(file, torrent, expected):
    release = read_release(file, torrent)
    assert (release.title, release.year, release.group, release.network, release.editions) == expected


@pytest.mark.parametrize("preset", PRESETS, ids=lambda preset: preset.id)
@pytest.mark.parametrize("language", ["hu", "en"])
def test_our_own_cards_are_complete(preset, language):
    drawings, names, modifiers = preview(preset.card, language=language, favourites=("hun",))
    assert (names, modifiers) == ([], [])
    assert len(drawings) == len(SAMPLES)
    for drawing in drawings:
        assert drawing.name
        assert drawing.description
        assert "{" not in drawing.name + drawing.description
        assert not any(line.endswith(("|", "·")) for line in drawing.description.splitlines())


def test_every_offered_field_exists_and_has_an_example():
    known = values_of(SAMPLES[0], language="hu", favourites=())
    for name, meaning, example in fields("en"):
        assert name in known
        assert meaning
        assert example


def test_unknown_names_are_listed_once_and_leave_no_trace():
    card = Card(name="{stream.seadex} a{stream.nincs}", description="{stream.nincs}{stream.size::furcsa}b")
    drawings, names, modifiers = preview(card, language="hu", favourites=())
    assert (names, modifiers) == (["stream.seadex", "stream.nincs"], ["furcsa"])
    assert (drawings[0].name, drawings[0].description) == (" a", "b")


def test_unreadable_saved_card_is_replaced_by_the_default(caplog):
    broken = Card(name="{a.b", description="")
    expected = draw(None, SAMPLES[0], language="hu", favourites=())
    assert draw(broken, SAMPLES[0], language="hu", favourites=()) == expected
    assert "Olvashatatlan kártyasablon" in caplog.text


def test_stream_list_uses_the_card_of_the_user(run_server, ncore):
    files = ["Film.2024.1080p.mkv", "minta.mkv", "leiras.nfo"]
    ncore.add("1", torrent_file("Film.2024.1080p.HUN-CSAPAT", files), imdb_id=MOVIE, seeders=7)
    with run_server() as server:
        name = '{stream.title} {stream.year} {stream.releaseGroup}{service.cached[""||" ⏳"]}'
        server.prefer(
            card={"name": name, "description": "{stream.uLanguages} {stream.indexer} {stream.seeders}"}
        )
        (stream,) = server.streams("movie", MOVIE)
        assert (stream["name"], stream["description"]) == ("Film 2024 CSAPAT ⏳", "Magyar nCore 7")
        assert stream["behaviorHints"]["filename"] == "Film.2024.1080p.mkv"
