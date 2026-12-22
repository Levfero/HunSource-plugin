"""Finding the right file. The torrents are real ones that caused trouble in StremHU Source."""

from datetime import date

import pytest

from hunsource.areas.discovery._numbering import (
    FINAL_SEASON,
    is_sample,
    parse_file_numbering,
    parse_numbering,
    parse_session,
)
from hunsource.areas.discovery._picking import may_contain, pick_file
from hunsource.areas.discovery._subtitles import following_episode
from hunsource.areas.engine import Torrent, TorrentFile
from hunsource.areas.metadata import Entry, Episode, Media


def torrent(name: str, *paths: str) -> Torrent:
    files = tuple(TorrentFile(i, path, 1000 + i, 0) for i, path in enumerate(paths))
    return Torrent("a", name, 1024, files, data=b"")


def episode(season: int, number: int, *, absolute: int | None = None, **details) -> Media:
    episodes = [Episode(season, number)] + ([Episode(None, absolute)] if absolute else [])
    return Media(("tt1",), ("Cím",), tuple(episodes), **details)


@pytest.mark.parametrize(
    ("name", "seasons", "episodes"),
    [
        ("Sorozat.S01E05.1080p.mkv", [1], [5]),
        ("sorozat_s02e10_hun.mkv", [2], [10]),
        ("Sorozat.S01E05-E07.mkv", [1], [5, 6, 7]),
        ("Sorozat.S01E05-07.1080p.mkv", [1], [5, 6, 7]),
        ("Lost.S06E17E18.The.End.1080p.BluRay.REMUX-Kataklysm.mkv", [6], [17, 18]),
        ("Sorozat S01E05 - 10 dolog.mkv", [1], [5]),
        ("Sorozat 1x05.avi", [1], [5]),
        ("Sorozat 2. évad 3. rész.mkv", [2], [3]),
        ("Sorozat 2.évad 03.mkv", [2], [3]),
        ("Season 2 Episode 4.mkv", [2], [4]),
        ("Muneca.Brava.E058.DTVrip.DivX.Hun-ufo.avi", [], [58]),
        ("Sorozat 12. rész 1920x1080 x264.mkv", [], [12]),
        ("[Csapat] Anime - 05 [1080p].mkv", [], [5]),
        ("[SubsPlease] One Piece - 1089 (1080p) [98E7B28B].mkv", [], [1089]),
        ("Anime - 1089v2 (720p).mkv", [], [1089]),
        ("One Piece - Egghead Arc - 1089.mkv", [], [1089]),
        ("One Piece 890-895.mkv", [], [890, 891, 892, 893, 894, 895]),
        ("Dragon.Ball.Z.141.HUN.JAP.1080p.16mm.mkv", [], [141]),
        ("Kimetsu no Yaiba - Yuukaku-hen 01.mkv", [], [1]),
        ("Demon.Slayer.Mugen.Train.Arc.E01.1080p.mkv", [], [1]),
        ("[AA] Miraculous Tales of Ladybug and Cat Noir 01 [D08B55E6].mkv", [], [1]),
        ("[AA] Miraculous Tales of Ladybug and Cat Noir 2 - 01 [F84B8E8A].mkv", [], [1]),
        ("The_Boondocks_-_04_-_A_Nagypapa_Bunyoja_[DVDRip-Hun-Eng-GaRuRuMoN].avi", [], [4]),
        ("The_Boondocks_-_2x15_-_A_Rumli-batya_Valosagshow_[DVDRip-Hun-Eng].avi", [2], [15]),
        ("Code Geass Hangyaku no Lelouch R2 - 02 (BD 1280x720 x264 AAC).mkv", [2], [2]),
        ("[Yousei-raws] Code Geass - Hangyaku no Lelouch 02 [BDrip 1920x1080 x264 FLAC].mkv", [], [2]),
        ("Mob Psycho 100 2nd Season - 02.mkv", [2], [2]),
        ("[Erai-raws] Shingeki no Kyojin The Final Season - 01 [1080p].mkv", [FINAL_SEASON], [1]),
        ("[ReinForce] Noragami OAD1 (DVDRip).mkv", [0], [1]),
        ("07 - Valami.mkv", [], [7]),
        ("12 - The 100.mkv", [], [12]),
        ("Ocean's 8.mkv", [], [8]),
        ("video.mkv", [], []),
    ],
)
def test_file_names(name, seasons, episodes):
    numbering = parse_file_numbering(name)
    assert (list(numbering.seasons), list(numbering.episodes)) == (seasons, episodes)


@pytest.mark.parametrize(
    ("name", "seasons", "episodes"),
    [
        ("The.Big.Bang.Theory.S01-S12.COMPLETE.1080p.BluRay.DD5.1.x264.HUN.ENG-pcroland", range(1, 13), []),
        ("Malcolm.in.the.Middle.S01-S07.READ.NFO.576p.NF.WEBRip.DD5.1.x264.HUN.ENG", range(1, 8), []),
        ("Two and a Half Men S01-S12 AMZN.WEB-DL1080p", range(1, 13), []),
        ("The_Boondocks_-_S01-S03_[DVDRip-Hun-Eng-GaRuRuMoN]", range(1, 4), []),
        ("Sorozat S01+S02+S04", [1, 2, 4], []),
        ("Sorozat 1-3. évad", [1, 2, 3], []),
        ("Sorozat Season 4", [4], []),
        ("The.Boys.S05.1080p.AMZN.WEB-DL.DDP5.1.Atmos.H.264.HUN.ENG-PTHD", [5], []),
        ("[nCore][hdser_hun]Tapsi_Hapsi_es_baratai_S02_720p.torrent", [2], []),
        ("Sorozat.1999-2000.S01.1080p", [1], []),
        ("House.of.the.Dragon.S03E03.1080p.AMZN.WEB-DL.DDP5.1.Atmos.H.264.HUN.ENG-PTHD", [3], [3]),
        ("01. Noragami", [1], []),
        ("02 - Noragami Aragoto", [2], []),
        ("24", [], []),
        ("Duck.Dodgers.Complete.Series.TvRip.DivX.XviD.Hun.Eng-KF", [], []),
        ("Film.2024.1080p.BluRay.x264", [], []),
    ],
)
def test_torrent_and_folder_names(name, seasons, episodes):
    numbering = parse_numbering(name)
    assert (list(numbering.seasons), list(numbering.episodes)) == (list(seasons), episodes)


BOONDOCKS = torrent(
    "The_Boondocks_-_S01-S03_[DVDRip-Hun-Eng-GaRuRuMoN]",
    "The_Boondocks_-_S01_[DVDRip]/The_Boondocks_-_04_-_A_Nagypapa_Bunyoja_[DVDRip-Hun-Eng].avi",
    "The_Boondocks_-_S01_[DVDRip]/The_Boondocks_-_13_-_Bajtars_[DVDRip-Hun-Eng].avi",
    "The_Boondocks_-_S02_[DVDRip]/The_Boondocks_-_2x15_-_A_Rumli-batya_[DVDRip-Hun-Eng].avi",
)
MIRACULOUS = torrent(
    "Miraculous S01-S04 (WEB-DL_1280x720)",
    "S01/[AA] Miraculous Tales of Ladybug and Cat Noir 01 [D08B55E6].mkv",
    "S02/[AA] Miraculous Tales of Ladybug and Cat Noir 2 - 01 [F84B8E8A].mkv",
)
NORAGAMI = torrent(
    "Noragami S01-S02 BDBOX (BD_1920x1080)",
    "Noragami S01-S02 BDBOX/00. Extrák/BD Menü/S02/Vol 2.mkv",
    "Noragami S01-S02 BDBOX/01. Noragami/[ReinForce] Noragami - 01 (BDRip).mkv",
    "Noragami S01-S02 BDBOX/01. Noragami/[ReinForce] Noragami OAD1 (DVDRip).mkv",
    "Noragami S01-S02 BDBOX/02. Noragami Aragoto/[ReinForce] Noragami Aragoto - 01 (BDRip).mkv",
    "Noragami S01-S02 BDBOX/02. Noragami Aragoto/[ReinForce] Noragami Aragoto - 02 (BDRip).mkv",
    "Noragami S01-S02 BDBOX/02. Noragami Aragoto/[ReinForce] Noragami Aragoto - 13 (BDRip).mkv",
)
ARAGOTO = torrent(
    "[AnimeRG] Noragami Aragoto S02 [1080p]",
    "Noragami Aragoto/Noragami Aragoto - 01 [1080p].mkv",
    "Noragami Aragoto/Noragami Aragoto - 02 [1080p].mkv",
    "Noragami Aragoto/Extras/Noragami Aragoto Menu.mkv",
    "Noragami Aragoto/Extras/01.mkv",
    "Noragami Aragoto/Extras/Noragami Aragoto OAD 01.mkv",
)
ONE_PIECE = torrent("One Piece Batch", "One Piece - 891.mkv", "One Piece - 892.mkv", "One Piece - 893.mkv")
ONE_PIECE_21 = torrent("One Piece Season 21", "One.Piece.S21E01.1080p.mkv", "One.Piece.S21E02.1080p.mkv")
ONE_PIECE_18 = torrent("One Piece S18 720p", *(f"x/One Piece - {n} [720p].mkv" for n in (747, 752, 781)))
AOT_OVA = torrent("Shingeki no Kyojin OVA", *(f"Shingeki no Kyojin OVA - {n:02}.mkv" for n in range(1, 9)))
AOT_FINAL = torrent(
    "[Erai-raws] Shingeki no Kyojin The Final Season",
    "[Erai-raws] Shingeki no Kyojin The Final Season - 01 [1080p].mkv",
)
YUUKAKU = torrent(
    "Kimetsu no Yaiba Yuukaku-hen",
    "Kimetsu no Yaiba - Yuukaku-hen - 01.mkv",
    "Kimetsu no Yaiba - Yuukaku-hen - 02.mkv",
)
FAMILY_GUY = torrent("Family Guy", "Family Guy/Season 1/08.avi", "Family Guy/Season 3/01.avi")
NARUTO = torrent("Naruto Pack", "Naruto - 005.mkv", "Naruto - 105.mkv")
CODE_GEASS = torrent(
    "Code Geass Lelouch of the Rebellion (BD_1280x720)",
    "Code Geass Hangyaku no Lelouch - 02 (BD 1280x720 x264 AAC).mkv",
    "Code Geass Hangyaku no Lelouch R2 - 02 (BD 1280x720 x264 AAC).mkv",
)


@pytest.mark.parametrize(
    ("pack", "wanted", "expected"),
    [
        (BOONDOCKS, episode(1, 4), "_04_"),
        (BOONDOCKS, episode(1, 13), "_13_"),
        (BOONDOCKS, episode(2, 15), "2x15"),
        (MIRACULOUS, episode(1, 1), "Noir 01"),
        (MIRACULOUS, episode(2, 1, absolute=27), "2 - 01"),
        # Extras and menus are not episodes, unless a special is asked for.
        (NORAGAMI, episode(1, 1), "Noragami - 01"),
        (NORAGAMI, episode(2, 1, absolute=13), "Aragoto - 01"),
        (NORAGAMI, episode(2, 2, absolute=14), "Aragoto - 02"),
        (NORAGAMI, episode(0, 1), "OAD1"),
        (torrent("Anime", "Anime NCOP 01.mkv", "Anime/Bonus/Anime - 01.mkv"), episode(1, 1), None),
        (ARAGOTO, episode(2, 1), "Aragoto - 01"),
        (ARAGOTO, episode(0, 1), "OAD 01"),
        # Counted from the beginning of the series, or by season: both find the same episode.
        (ONE_PIECE, episode(21, 1, absolute=892), "892"),
        (ONE_PIECE_21, Media(("tt1",), (), (Episode(1, 892), Episode(21, 1))), "S21E01"),
        (torrent("One Piece S01 480p", "x/One Piece - 01.mkv", "x/One Piece - 09.mkv"), episode(2, 1, absolute=9), "09"),
        (torrent("One Piece S02 720p", "x/One Piece - 62.mkv", "x/One Piece - 63.mkv"), episode(5, 1, absolute=62), "62"),
        (torrent("Naruto Shippuden", "Naruto Shippuden - 500.mkv"), episode(22, 42, absolute=500), "500"),
        (torrent("Dragon.Ball.Z.S01-S09", "Dragon.Ball.Z.E141.BDrip.mkv"), episode(5, 2, absolute=141), "E141"),
        # The season is given, but the files are still counted from the beginning.
        (ONE_PIECE_18, episode(18, 6, absolute=752), "752"),
        (ONE_PIECE_18, episode(19, 2, absolute=781), "781"),
        (ONE_PIECE_18, episode(18, 7, absolute=753), None),
        (torrent("One Piece", "Season 17/One Piece - 746.mkv", "Season 18/One Piece - 752.mkv"), episode(18, 6, absolute=752), "752"),
        (torrent("x", "One.Piece.S24E1174.1080p.WEB.H264-SENPAI.mkv"), episode(23, 19, absolute=1174), "E1174"),
        (torrent("Anime S02", "Anime - 13.mkv", "Anime - 14.mkv"), episode(2, 2, absolute=14), None),
        (torrent("Anime", "Season 1/105.mkv", "Season 2/201.mkv"), episode(5, 1, absolute=105), None),
        # Numbers start again in each season folder, so 08 is not the eighth episode of the series.
        (FAMILY_GUY, episode(2, 1, absolute=8), None),
        (FAMILY_GUY, episode(3, 1, absolute=29), "Season 3"),
        (NARUTO, episode(1, 5), "005"),
        (torrent("Naruto", "Naruto/Season 1/105.avi", "Naruto/Season 1/106.avi"), episode(1, 5), "105"),
        # A different season is never offered.
        (torrent("AoT", "Attack.on.Titan.S01E02.BDRIP.x264-Krissz.mkv"), episode(3, 2, absolute=39), None),
        (torrent("x", "Shingeki no Kyojin - 02 (BD 1280x720).mkv"), episode(3, 2, absolute=39), None),
        (torrent("x", "attack.on.titan.s03e02.dubbed.hdtv.x264-w4f.mkv"), episode(3, 2, absolute=39), "s03e02"),
        (torrent("x", "[ReinForce] Shingeki no Kyojin - 39 (BDRip).mkv"), episode(3, 2, absolute=39), "39"),
        (CODE_GEASS, episode(2, 2), "R2"),
        (CODE_GEASS, episode(1, 2), "Lelouch - 02"),
        # Which season the final one is depends on the series.
        (AOT_FINAL, episode(4, 1, last_season=4), "Final Season - 01"),
        (AOT_FINAL, episode(3, 1, last_season=4), None),
        (AOT_FINAL, episode(1, 1), None),
        # Numbers within a Kitsu entry only count if the torrent is about that entry.
        (YUUKAKU, episode(2, 8, entry=Entry(("Demon Slayer", "Kimetsu no Yaiba: Yuukaku-hen"), 1)), "hen - 01"),
        (torrent("Kimetsu no Yaiba", "Kimetsu no Yaiba - 01.mkv"), episode(2, 8, entry=Entry(("Entertainment District", "Kimetsu no Yaiba: Yuukaku-hen"), 1)), None),
        # OVAs are counted on their own, but on IMDb together with every other special.
        (AOT_OVA, episode(0, 7, entry=Entry(("Shingeki no Kyojin OVA",), 1)), "OVA - 01"),
        (AOT_OVA, episode(0, 12, entry=Entry(("Shingeki no Kyojin OVA",), 2)), "OVA - 02"),
        (AOT_OVA, episode(0, 7, entry=Entry(("Attack on Titan: No Regrets",), 1)), None),
        (AOT_OVA, episode(0, 1, entry=Entry(("Attack on Titan: No Regrets",), 1)), "OVA - 01"),
        (AOT_OVA, episode(1, 7, entry=Entry(("Shingeki no Kyojin",), 7)), None),
        (torrent("AoT", "OVA/07.mkv", "OVA/08.mkv"), episode(0, 7, entry=Entry(("AoT OVA",), 1)), None),
        (torrent("Anime S01-S02", "OVAs/Anime OAD01.mkv", "OVAs/Anime OAD07.mkv"), episode(0, 7, entry=Entry(("Anime OVA",), 1)), "OAD01"),
        (torrent("Anime OVA - 01", "abc.mkv"), episode(0, 7, entry=Entry(("Anime OVA",), 1)), "abc"),
        (torrent("AoT", "AoT.S00E01.mkv", "AoT.S00E07.mkv"), episode(0, 7, entry=Entry(("AoT",), 1)), "S00E07"),
        (torrent("Sorozat.S00E05", "abc.mkv"), episode(1, 5), None),
        (torrent("Sorozat.S00E05", "abc.mkv"), episode(0, 5), "abc"),
        # The name of the folder or the torrent helps when the file's name says nothing.
        (torrent("Sorozat.S01E04.1080p", "abc.mkv"), episode(1, 4), "abc"),
        (torrent("Sorozat.S01E04.1080p", "abc.mkv"), episode(1, 5), None),
        (torrent("Sorozat.S01", "Sorozat.S01E04/abc.mkv", "Sorozat.S01E05/def.mkv"), episode(1, 5), "def"),
        (torrent("Sorozat.S01", "Sorozat.S01E04.sample.mkv", "S01E04/sample.mkv"), episode(1, 4), "S01E04.sample"),
        (torrent("Muneca.Brava.Complete", "Muneca.Brava.E058.avi", "Muneca.Brava.E203.avi"), episode(1, 203), "E203"),
    ],
)  # fmt: skip
def test_episodes(pack, wanted, expected):
    file = pick_file(pack, wanted)
    assert (expected in file.path) if file and expected else file is expected


def test_movie_is_the_largest_video_but_never_a_sample():
    superman = torrent("Superman.2025", "superman.2025.hun-trinity.mkv", "sample/sample.mkv", "superman.nfo")
    file = pick_file(superman, Media(("tt1",)))
    assert file is not None
    assert file.name == "superman.2025.hun-trinity.mkv"


@pytest.mark.parametrize(
    ("name", "sample"),
    [
        ("film-sample.mkv", True),
        ("Sample.mkv", True),
        ("Noragami Aragoto Menü.mkv", True),
        ("The.Menu.2022.1080p.mkv", False),
        ("The.Bear.S02E07.The.Menu.mkv", False),
        ("Free.Sample.2012.1080p.mkv", False),
    ],
)
def test_samples(name, sample):
    assert is_sample(name) is sample


PACK = torrent(
    "Sorozat.S01-S02.1080p",
    "S01/Sorozat.S01E01.mkv",
    "S01/Sorozat.S01E02.mkv",
    "S01/Sorozat.S01E02.hun.srt",
    "S01/Sorozat.S01E03E04.mkv",
    "S01/Sorozat.S01E05.mkv",
    "S02/Sorozat.S02E01.mkv",
    "S02/Sorozat.S02E02.mkv",
    "Extras/Sorozat.S00E01.mkv",
    "Extras/Sorozat.S00E02.mkv",
)
ANIME = torrent(
    "Naruto Shippuuden", "Naruto - 061.mkv", "Naruto - 062.mkv", "Naruto - 062.srt", "NCOP 63.mkv"
)


@pytest.mark.parametrize(
    ("pack", "video", "following"),
    [
        (PACK, 0, [1, 2]),  # with its subtitle
        (PACK, 1, [3]),
        (PACK, 3, [4]),  # a file with two episodes
        (PACK, 4, [5]),  # the next season
        (PACK, 6, []),
        (PACK, 7, []),  # specials do not follow each other
        (ANIME, 0, [1, 2]),
        (ANIME, 1, []),  # an opening is not an episode
        (torrent("Anime The Final Season", "Anime - 01.mkv", "Anime - 02.mkv"), 0, [1]),
        (torrent("Anime The Final Season", "Anime - 02.mkv", "Extras/Anime - 01.mkv"), 0, []),
        (torrent("Film.2024", "Film.2024.mkv", "Sample/sample.mkv"), 0, []),
        (torrent("Sorozat.S01E01", "sorozat.s01e01.mkv"), 0, []),
    ],
)
def test_next_episode_in_the_same_torrent(pack, video, following):
    assert [file.index for file in following_episode(pack, pack.files[video])] == following


@pytest.mark.parametrize(
    ("name", "aired", "round_number", "seasons"),
    [
        ("Formula1.2026.12.06.Abu.Dhabi.Futam.HDTV.720p.x264.Hun-BLG.mkv", date(2026, 12, 6), None, []),
        ("Formula.1.2026.R21.2160p.Las.Vegas.Race.F1TV.UHD.mkv", None, 21, [2026]),
        ("jvc-f1.2026.r21.ver.hdtv.1080i.mkv", None, 21, [2026]),
        ("jvc-f1.2026.r03.2.szab.hdtv.1080i.mkv", None, 3, [2026]),
        ("Formula1.2026.R03.Japan.2.Szabadedzes.HDTV.HUN.1080i.H.264-JVC", None, 3, [2026]),
        ("Formula.1.2026x21.Las.Vegas.Race.SkyF1HD.1080p", None, 21, [2026]),
        ("The.Daily.Show.2026.05.12.1080p.WEB.h264.mkv", date(2026, 5, 12), None, []),
        ("Film.2024.1080p.BluRay.x264.mkv", None, None, []),
        ("Avatar.2009.R5.DVDRip.XviD", None, None, []),
        ("Avatar.2009.R5.DVDRip.XviD.mkv", None, None, []),
        ("Code Geass Hangyaku no Lelouch R2 - 02.mkv", None, None, [2]),
    ],
)
def test_dated_and_round_names(name, aired, round_number, seasons):
    numbering = parse_file_numbering(name) if name.endswith(".mkv") else parse_numbering(name)
    assert (numbering.aired, numbering.round_number, list(numbering.seasons)) == (
        aired,
        round_number,
        seasons,
    )


def test_anime_with_date_in_name_keeps_its_episode_number():
    for file_name in (
        "[2019.07.10] Anime - 02.mkv",
        "[2019.07.10] Anime 02.mkv",
        "2019.07.10 Anime - 02.mkv",
    ):
        numbering = parse_file_numbering(file_name)
        assert (list(numbering.seasons), list(numbering.episodes)) == ([], [2])
        pack = torrent("Anime", file_name)
        assert pick_file(pack, episode(1, 2)) is not None


def test_season_pack_with_date_in_torrent_name_picks_exact_episode():
    pack = torrent(
        "Sorozat.2024.03.04.1080p",
        "Sorozat - 01.mkv",
        "Sorozat - 02.mkv",
        "Sorozat - 03.mkv",
        "Sorozat - 04.mkv",
    )
    picked = pick_file(pack, episode(1, 2, aired=date(2024, 3, 4)))
    assert picked is not None
    assert picked.name == "Sorozat - 02.mkv"


def test_formula1_without_date_or_round_matches_by_year_event_and_session():
    vegas_hu = torrent(
        "Forma.1.2026.Las.Vegasi.Nagydij.Verseny.HDTV.1080p",
        "Forma.1.2026.Las.Vegasi.Nagydij.Verseny.HDTV.1080p.mkv",
    )
    vegas_quali = torrent(
        "Forma.1.2026.Las.Vegasi.Nagydij.Idomero.HDTV.1080p",
        "Forma.1.2026.Las.Vegasi.Nagydij.Idomero.HDTV.1080p.mkv",
    )
    hungary_hu = torrent(
        "Forma.1.2026.Magyar.Nagydij.Futam.HDTV.720p",
        "Forma.1.2026.Magyar.Nagydij.Futam.HDTV.720p.mkv",
    )
    wanted_vegas = episode(
        2026, 114, aired=date(2026, 11, 21), episode_title="Las Vegas (Race)", round_number=21
    )
    wanted_hungary = episode(
        2026, 64, aired=date(2026, 7, 26), episode_title="Hungary (Race)", round_number=11
    )
    assert pick_file(vegas_hu, wanted_vegas) is not None
    assert pick_file(vegas_quali, wanted_vegas) is None
    assert pick_file(hungary_hu, wanted_hungary) is not None
    assert pick_file(hungary_hu, wanted_vegas) is None


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("Abu Dhabi (Race)", "race"),
        ("Las Vegas (Qualifying)", "qualifying"),
        ("China (Sprint Race)", "sprint"),
        ("China (Sprint Qualifying)", "sprint_qualifying"),
        ("China (Sprint Shootout)", "sprint_qualifying"),
        ("China (Practice)", "practice"),
        ("Japan (Practice 2)", "practice_2"),
        ("Formula1.2026.12.06.Abu.Dhabi.Futam.HDTV.720p.x264.Hun-BLG", "race"),
        ("Formula1.2026.11.07.Brazil.Idomero.HDTV.720p.x264.Hun-BLG", "qualifying"),
        ("jvc-f1.2026.r21.ver.hdtv.1080i.mkv", "race"),
        ("jvc-f1.2026.r21.ido.hdtv.1080i.mkv", "qualifying"),
        ("Formula1.2026.R03.Japan.2.Szabadedzes.HDTV.HUN.1080i.H.264-JVC", "practice_2"),
        ("Formula.1.2026.R02.China.Sprint.Idomero.HDTV.720p.x264.Hun-BLG", "sprint_qualifying"),
        ("Formula.1.2026.R02.China.Sprint.Futam.HDTV.720p.x264.Hun-BLG", "sprint"),
        ("Formula1.2026.R17.Szingapur.Sprintidomero.HDTV.HUN.1080i.H.264-JVC", "sprint_qualifying"),
        ("Formula1.2026.R04.Miami.Sprintfutam.HDTV.HUN.1080i.H.264-JVC", "sprint"),
        ("01.Pre-Race.Buildup.mp4", None),
        ("02.Race.Session.mp4", "race"),
        ("03.Post-Race.Analysis.mp4", None),
        ("The.Daily.Show.2026.05.12.1080p.WEB.h264.mkv", None),
    ],
)
def test_session_detection(text, expected):
    assert parse_session(text) == expected


F1_BLG_ABU = torrent(
    "Formula1.2026.12.06.Abu.Dhabi.Futam.HDTV.720p.x264.Hun-BLG",
    "Formula1.2026.12.06.Abu.Dhabi.Futam.HDTV.720p.x264.Hun-BLG.mkv",
)
F1_BLG_VEGAS = torrent(
    "Formula1.2026.11.22.Las.Vegas.Futam.HDTV.720p.x264.Hun-BLG",
    "Formula1.2026.11.22.Las.Vegas.Futam.HDTV.720p.x264.Hun-BLG.mkv",
)
F1_JVC_VEGAS_RACE = torrent(
    "Formula1.2026.R21.Las.Vegas.Verseny.HDTV.HUN.1080i.H.264-JVC",
    "jvc-f1.2026.r21.ver.hdtv.1080i.mkv",
    "Sample.mkv",
)
F1_JVC_VEGAS_QUALI = torrent(
    "Formula1.2026.R21.Las.Vegas.Idomero.HDTV.HUN.1080i.H.264-JVC",
    "jvc-f1.2026.r21.ido.hdtv.1080i.mkv",
)
F1_JVC_JAPAN_FP2 = torrent(
    "Formula1.2026.R03.Japan.2.Szabadedzes.HDTV.HUN.1080i.H.264-JVC",
    "jvc-f1.2026.r03.fp2.hdtv.1080i.mkv",
)
F1_SKY_VEGAS = torrent(
    "Formula.1.2026x21.Las.Vegas.Race.SkyF1HD.1080p",
    "01.Pre-Race.Buildup.mp4",
    "02.Race.Session.mp4",
    "03.Post-Race.Analysis.mp4",
)
DAILY_SHOW = torrent(
    "The.Daily.Show.2026.05.12.1080p.WEB.h264",
    "The.Daily.Show.2026.05.12.1080p.WEB.h264.mkv",
)


@pytest.mark.parametrize(
    ("pack", "wanted", "expected"),
    [
        (
            F1_BLG_ABU,
            episode(2026, 124, aired=date(2026, 12, 6), episode_title="Abu Dhabi (Race)", round_number=23),
            "Abu.Dhabi.Futam",
        ),
        # Qualifying on the previous day must never match the Race torrent.
        (
            F1_BLG_ABU,
            episode(
                2026, 123, aired=date(2026, 12, 5), episode_title="Abu Dhabi (Qualifying)", round_number=23
            ),
            None,
        ),
        # Late-night US race shifted by +1 day in European broadcast date.
        (
            F1_BLG_VEGAS,
            episode(2026, 114, aired=date(2026, 11, 21), episode_title="Las Vegas (Race)", round_number=21),
            "Las.Vegas.Futam",
        ),
        (
            F1_JVC_VEGAS_RACE,
            episode(2026, 114, aired=date(2026, 11, 21), episode_title="Las Vegas (Race)", round_number=21),
            "r21.ver",
        ),
        (
            F1_JVC_VEGAS_QUALI,
            episode(2026, 114, aired=date(2026, 11, 21), episode_title="Las Vegas (Race)", round_number=21),
            None,
        ),
        (
            F1_JVC_VEGAS_QUALI,
            episode(
                2026, 113, aired=date(2026, 11, 20), episode_title="Las Vegas (Qualifying)", round_number=21
            ),
            "r21.ido",
        ),
        (
            F1_JVC_JAPAN_FP2,
            episode(2026, 21, aired=date(2026, 3, 27), episode_title="Japan (Practice 2)", round_number=3),
            "r03.fp2",
        ),
        (
            F1_JVC_JAPAN_FP2,
            episode(2026, 20, aired=date(2026, 3, 27), episode_title="Japan (Practice 1)", round_number=3),
            None,
        ),
        # Multi-file SkyF1 pack picks the main race session, not pre-/post-race buildup.
        (
            F1_SKY_VEGAS,
            episode(2026, 114, aired=date(2026, 11, 21), episode_title="Las Vegas (Race)", round_number=21),
            "02.Race.Session",
        ),
        # Generic dated show without motorsport session labels.
        (DAILY_SHOW, episode(31, 40, aired=date(2026, 5, 12)), "2026.05.12"),
        (DAILY_SHOW, episode(31, 41, aired=date(2026, 5, 13)), None),
    ],
)
def test_dated_and_round_episodes(pack, wanted, expected):
    file = pick_file(pack, wanted)
    assert (expected in file.path) if file and expected else file is expected


def test_number_of_a_file_is_stronger_than_its_date():
    """Two episodes are often aired on the same day."""
    show = torrent("Show.S01E05.2024.03.04", "Show.S01E05.2024.03.04.1080p.mkv")
    fifth, sixth = (Media(("tt1",), (), (Episode(1, n),), aired=date(2024, 3, 4)) for n in (5, 6))
    assert pick_file(show, fifth)
    assert pick_file(show, sixth) is None


@pytest.mark.parametrize(
    ("name", "expected"),
    [
        ("Sorozat.S03E02.1080p", True),
        ("Sorozat.S03E01-E04", True),
        ("Sorozat.S03.1080p", True),
        ("Sorozat.S01-S05", True),
        ("Sorozat.Complete", True),
        ("[Csoport] Sorozat - 39", True),  # counted from the beginning of the series
        ("", True),
        ("Sorozat.S03E03.1080p", False),
        ("Sorozat.S02E02.1080p", False),
        ("Sorozat.S02.1080p", True),  # its files may be counted from the beginning too
        ("Sorozat OVA - 02", False),
    ],
)
def test_guess_from_the_name_of_the_torrent(name, expected):
    assert may_contain(name, episode(3, 2, absolute=39)) is expected


def test_guess_for_a_whole_season():
    assert may_contain("Sorozat.S03E07", episode(3, 1), whole_season=True)
    assert not may_contain("Sorozat.S02E01", episode(3, 1), whole_season=True)
    assert not may_contain("Sorozat.S02.1080p", episode(3, 1))
