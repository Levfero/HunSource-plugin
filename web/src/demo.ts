// Client-side mock backend used only when built with `VITE_DEMO=1` for the interactive guide demo.
// Tree-shaken out of normal production builds.

import type { components } from "./api-types";
import { language, t } from "./language";

type Schemas = components["schemas"];

export const IS_DEMO = import.meta.env.VITE_DEMO === "1";

const DEMO_HOST = "http://192.168.1.10:7070";
const MAJOMPARADE = "Majompar\u00e1d\u00e9";
const GB = 1024 ** 3;
const MB = 1024 ** 2;

const minsAgo = (minutes: number) => new Date(Date.now() - minutes * 60_000).toISOString();
const daysFromNow = (days: number) => new Date(Date.now() + days * 86_400_000).toISOString();

const ANNA: Schemas["UserView"] = {
  id: "1",
  name: "Anna",
  is_admin: true,
  can_log_in: true,
  max_streams: null,
  max_age: null,
  max_storage_gb: null,
  used_storage_bytes: Math.round(35.8 * GB),
  allowed_trackers: null,
  addon_url: `${DEMO_HOST}/api/demo-anna-key/stremio/manifest.json`,
};

const BENCE: Schemas["UserView"] = {
  id: "2",
  name: "Bence",
  is_admin: false,
  can_log_in: false,
  max_streams: 2,
  max_age: 12,
  max_storage_gb: 50,
  used_storage_bytes: Math.round(18.4 * GB),
  allowed_trackers: ["ncore"],
  addon_url: `${DEMO_HOST}/api/demo-bence-key/stremio/manifest.json`,
};

function demoPreferences(): Schemas["Preferences"] {
  return {
    languages: ["hun"],
    resolutions: [2160, 1080, 720, 576, 480],
    sources: ["Remux", "BluRay", "WEB-DL", "WEBRip", "HDTV", "DVD", "CAM"],
    pictures: ["DV", "HDR", "SDR"],
    sounds: ["Atmos", "DTS:X", "TrueHD", "DTS-HD", "FLAC", "DTS", "DD+", "DD", "AAC"],
    trackers: [],
    order: ["seeders", "language", "resolution"],
    hidden_sources: ["CAM"],
    hidden_codecs: [],
    hide_hdr: false,
    hide_3d: true,
    min_seeders: 0,
    max_size_gb: null,
    max_per_resolution: 2,
    borrow_subtitles: true,
    player_search: true,
    downloaded_catalog: false,
    show_storage: true,
    text_language: language,
    card: null,
  };
}

function demoCards(): Schemas["CardChoices"] {
  const presets: Schemas["PresetView"][] = [
    {
      id: "default",
      label: t("Alapértelmezett"),
      card: {
        name: '{stream.resolution}{? · {stream.visualTags}?}{service.cached[" · ⚡ {text.downloaded}"||"{? · ⬇️ {stream.downloadProgress}?}"]}\n────────────────',
        description:
          "🎬 {stream.filename}\n🎥 {stream.quality}{? · {stream.encode}?}\n🔊 {stream.languages}{? · {stream.audioTags}?}\n💾 {stream.size} · 👥 {stream.seeders}\n🧲 {addon.name}",
      },
    },
    {
      id: "short",
      label: t("Tömör"),
      card: {
        name: '{stream.resolution}{service.cached[" ⚡"||""]}',
        description: "{stream.languages} · {stream.size} · 👥 {stream.seeders} · {addon.name}",
      },
    },
    {
      id: "classic",
      label: t("Klasszikus"),
      card: {
        name: '{stream.resolution}{? | {stream.visualTags}?}{service.cached[" | ⚡ {text.downloaded}"||"{? | ⬇️ {stream.downloadProgress}?}"]}',
        description:
          "🧲 {addon.name} | 👥 {stream.seeders} | 💾 {stream.size}\n{stream.languages}{? | {stream.quality}?}{? | {stream.encode}?}{? | {stream.audioTags}?}\n📁 {stream.filename}",
      },
    },
    {
      id: "cinema",
      label: t("Mozi"),
      card: {
        name: '🎬 {stream.resolution}{? · {stream.visualTags}?}\n{service.cached["⚡ {text.downloaded}"||"{?⬇️ {stream.downloadProgress}?}"]}',
        description:
          "🔊 {stream.languages}\n🎞️ {stream.quality}{? · {stream.encode}?}{? · 🎧 {stream.audioTags}?}\n💾 {stream.size} · 👥 {stream.seeders} · 🧲 {addon.name}",
      },
    },
  ];
  const fields: Schemas["FieldView"][] = [
    { name: "stream.resolution", meaning: t("Felbontás"), example: "2160p" },
    { name: "stream.quality", meaning: t("Forrás"), example: "WEB-DL" },
    { name: "stream.encode", meaning: t("Kódolás"), example: "x265" },
    { name: "stream.visualTags", meaning: "HDR", example: "DV" },
    { name: "stream.audioTags", meaning: t("Hang formátuma"), example: "Atmos 5.1" },
    { name: "stream.languages", meaning: t("Nyelvek"), example: `🇭🇺 ${t("Magyar")}` },
    { name: "stream.size", meaning: t("Méret"), example: "24.6 GiB" },
    { name: "stream.seeders", meaning: t("Seederek száma"), example: "128" },
    { name: "addon.name", meaning: "Tracker", example: "nCore" },
    { name: "stream.filename", meaning: t("Fájlnév"), example: "Film.2024.mkv" },
  ];
  return { presets, fields };
}

type SampleStream = {
  cached: boolean;
  values: Record<string, string>;
};

function sampleStreams(lang: Schemas["Language"]): SampleStream[] {
  const hu = lang === "en" ? "Hungarian" : "Magyar";
  const en = lang === "en" ? "English" : "Angol";
  const jp = lang === "en" ? "Japanese" : "Jap\u00e1n";
  const sub = lang === "en" ? "Hungarian subtitles" : "Magyar felirat";
  const downloaded = lang === "en" ? "Downloaded" : "Let\u00f6ltve";
  const last = lang === "en" ? "Used last time" : "Legut\u00f3bb haszn\u00e1lt";
  return [
    {
      cached: true,
      values: {
        "stream.resolution": "2160p",
        "stream.visualTags": "DV",
        "stream.quality": "WEB-DL",
        "stream.encode": "x265",
        "stream.audioTags": "Atmos 5.1",
        "stream.languages": `🇭🇺 ${hu}, 🇬🇧 ${en} | 💬 ${sub}`,
        "stream.size": "24.6 GiB",
        "stream.seeders": "128",
        "stream.downloadProgress": "100%",
        "addon.name": "nCore, HunTorrent",
        "stream.filename": "A.Kek.Vilagitotorony.2024.2160p.WEB-DL.DV.Atmos.5.1.H.265.HUN.ENG-MiNTA.mkv",
        "text.downloaded": downloaded,
      },
    },
    {
      cached: false,
      values: {
        "stream.resolution": `1080p | 🕒 ${last}`,
        "stream.visualTags": "",
        "stream.quality": "BluRay",
        "stream.encode": "x264",
        "stream.audioTags": "DTS 5.1",
        "stream.languages": `🇭🇺 ${hu}`,
        "stream.size": "3.42 GiB",
        "stream.seeders": "41",
        "stream.downloadProgress": "42%",
        "addon.name": "nCore",
        "stream.filename": "Kisvarosi.Mesek.S02E05.1080p.BluRay.DTS.5.1.x264.HUN-PELDA.mkv",
        "text.downloaded": downloaded,
      },
    },
    {
      cached: false,
      values: {
        "stream.resolution": "1080p",
        "stream.visualTags": "",
        "stream.quality": "WEB-DL",
        "stream.encode": "",
        "stream.audioTags": "",
        "stream.languages": `🇯🇵 ${jp} | 💬 ${sub}`,
        "stream.size": "1.31 GiB",
        "stream.seeders": "7",
        "stream.downloadProgress": "",
        "addon.name": MAJOMPARADE,
        "stream.filename": "[Proba] Hoshi no Machi - 13 (1080p).mkv",
        "text.downloaded": downloaded,
      },
    },
  ];
}

function renderTemplate(template: string, sample: SampleStream, unknown: Set<string>): string {
  const withCached = template.replace(
    /\{service\.cached\["([^"]*)"\|\|"([^"]*)"\]\}/g,
    (_, yes: string, no: string) => (sample.cached ? yes : no),
  );
  const withOptional = withCached.replace(/\{\?([^{}]*\{([^{}]+)\}[^{}]*)\?\}/g, (_, body: string, key) => {
    const val = sample.values[key];
    if (val === undefined) {
      unknown.add(key);
      return "";
    }
    return val ? body.replace(`{${key}}`, val) : "";
  });
  return withOptional.replace(/\{([a-zA-Z0-9_.]+)\}/g, (_, key: string) => {
    const val = sample.values[key];
    if (val === undefined) {
      unknown.add(key);
      return "";
    }
    return val;
  });
}

function renderPreview(draft: Schemas["CardDraft"]): Schemas["CardPreview"] {
  const unknown = new Set<string>();
  const examples = sampleStreams(draft.text_language).map((sample) => ({
    name: renderTemplate(draft.card.name, sample, unknown),
    description: renderTemplate(draft.card.description, sample, unknown),
  }));
  return { examples, unknown: [...unknown] };
}

function demoTrackers(): Schemas["TrackerView"][] {
  return [
    {
      id: "ncore",
      name: "nCore",
      has_two_factor: true,
      username: "anna",
      problem: null,
      whole_torrents: false,
      must_be_whole: false,
      heeds_owed: true,
      needs_cookie: false,
      site: "https://ncore.pro",
    },
    {
      id: "majomparade",
      name: MAJOMPARADE,
      has_two_factor: false,
      username: "anna",
      problem: null,
      whole_torrents: true,
      must_be_whole: true,
      heeds_owed: true,
      needs_cookie: false,
      site: "https://majomparade.eu",
    },
    {
      id: "bithumen",
      name: "BitHUmen",
      has_two_factor: false,
      username: null,
      problem: null,
      whole_torrents: false,
      must_be_whole: false,
      heeds_owed: true,
      needs_cookie: false,
      site: "https://bithumen.be",
    },
    {
      id: "huntorrent",
      name: "HunTorrent",
      has_two_factor: false,
      username: null,
      problem: null,
      whole_torrents: false,
      must_be_whole: false,
      heeds_owed: true,
      needs_cookie: true,
      site: "https://huntorrent.org",
    },
    {
      id: "insane",
      name: "iNSANE",
      has_two_factor: false,
      username: null,
      problem: null,
      whole_torrents: false,
      must_be_whole: false,
      heeds_owed: true,
      needs_cookie: false,
      site: "https://newinsane.info",
    },
    {
      id: "filelist",
      name: "FileList",
      has_two_factor: false,
      username: null,
      problem: null,
      whole_torrents: false,
      must_be_whole: false,
      heeds_owed: true,
      needs_cookie: false,
      site: "https://filelist.io",
    },
    {
      id: "iptorrents",
      name: "IPTorrents",
      has_two_factor: false,
      username: null,
      problem: null,
      whole_torrents: false,
      must_be_whole: false,
      heeds_owed: true,
      needs_cookie: false,
      site: "https://iptorrents.com",
    },
  ];
}

function demoTorrents(): Schemas["StorageView"] {
  return {
    free_space: Math.round(1.2 * 1024 ** 4),
    torrents: [
      {
        info_hash: "a1b2c3d4e5f60718293a4b5c6d7e8f9012345678",
        name: "Kitalalt.Film.2024.2160p.WEB-DL.HUN-PROBA",
        tracker: "nCore",
        page: "https://ncore.pro",
        watched_at: minsAgo(2),
        is_kept: false,
        is_whole: false,
        heeds_owed: true,
        is_owed: false,
        time_left: null,
        due_at: daysFromNow(14),
        in_use: true,
        size: Math.round(24.6 * GB),
        full_size: Math.round(24.6 * GB),
        uploaded: Math.round(4.2 * GB),
        peers: 6,
        download_rate: 0,
        upload_rate: Math.round(1.4 * MB),
        started_by: "Anna",
      },
      {
        info_hash: "b2c3d4e5f60718293a4b5c6d7e8f901234567890",
        name: "Kitalalt.Sorozat.S01.1080p.WEB-DL.HUN-PROBA",
        tracker: "nCore",
        page: "https://ncore.pro",
        watched_at: minsAgo(15),
        is_kept: false,
        is_whole: false,
        heeds_owed: true,
        is_owed: true,
        time_left: t("1 nap 14 óra"),
        due_at: daysFromNow(1),
        in_use: true,
        size: Math.round(18.4 * GB),
        full_size: Math.round(44.0 * GB),
        uploaded: Math.round(1.1 * GB),
        peers: 9,
        download_rate: Math.round(6.8 * MB),
        upload_rate: Math.round(420 * 1024),
        started_by: "Bence",
      },
      {
        info_hash: "c3d4e5f60718293a4b5c6d7e8f901234567890ab",
        name: "A.Kek.Vilagitotorony.2024.1080p.BluRay.HUN-MiNTA",
        tracker: MAJOMPARADE,
        page: "https://majomparade.eu",
        watched_at: minsAgo(60 * 48),
        is_kept: true,
        is_whole: true,
        heeds_owed: true,
        is_owed: false,
        time_left: null,
        due_at: null,
        in_use: false,
        size: Math.round(11.2 * GB),
        full_size: Math.round(11.2 * GB),
        uploaded: Math.round(19.8 * GB),
        peers: 3,
        download_rate: 0,
        upload_rate: Math.round(680 * 1024),
        started_by: "Anna",
      },
    ],
  };
}

function demoTorrentDetails(hash: string): Schemas["TorrentDetails"] {
  if (hash.startsWith("b2")) {
    return {
      added_at: minsAgo(60 * 34),
      downloaded: Math.round(18.4 * GB),
      uploaded: Math.round(1.1 * GB),
      seeding_seconds: 34 * 3600,
      piece_size: 4 * MB,
      pieces: 11264,
      pieces_done: 4710,
      connected_seeders: 7,
      all_seeders: 38,
      connected_downloaders: 2,
      all_downloaders: 4,
      next_announce_seconds: 840,
      trackers: [{ host: "t.ncore.pro", state: "works", message: "" }],
      files: [
        {
          path: "Kitalalt.Sorozat.S01.1080p.WEB-DL.HUN-PROBA/S01E01.mkv",
          size: Math.round(5.5 * GB),
          done: Math.round(5.5 * GB),
        },
        {
          path: "Kitalalt.Sorozat.S01.1080p.WEB-DL.HUN-PROBA/S01E02.mkv",
          size: Math.round(5.5 * GB),
          done: Math.round(5.5 * GB),
        },
        {
          path: "Kitalalt.Sorozat.S01.1080p.WEB-DL.HUN-PROBA/S01E03.mkv",
          size: Math.round(5.5 * GB),
          done: Math.round(5.5 * GB),
        },
        {
          path: "Kitalalt.Sorozat.S01.1080p.WEB-DL.HUN-PROBA/S01E04.mkv",
          size: Math.round(5.5 * GB),
          done: Math.round(1.9 * GB),
        },
        {
          path: "Kitalalt.Sorozat.S01.1080p.WEB-DL.HUN-PROBA/S01E04.hu.srt",
          size: 64 * 1024,
          done: 64 * 1024,
        },
      ],
    };
  }
  const isKept = hash.startsWith("c3");
  const total = Math.round((isKept ? 11.2 : 24.6) * GB);
  return {
    added_at: minsAgo(isKept ? 60 * 52 : 60 * 78),
    downloaded: total,
    uploaded: Math.round((isKept ? 19.8 : 4.2) * GB),
    seeding_seconds: (isKept ? 52 : 78) * 3600,
    piece_size: 8 * MB,
    pieces: isKept ? 1434 : 3149,
    pieces_done: isKept ? 1434 : 3149,
    connected_seeders: 4,
    all_seeders: 128,
    connected_downloaders: 2,
    all_downloaders: 5,
    next_announce_seconds: 1220,
    trackers: [{ host: isKept ? "tracker.majomparade.eu" : "t.ncore.pro", state: "works", message: "" }],
    files: [
      {
        path: isKept
          ? "A.Kek.Vilagitotorony.2024.1080p.BluRay.HUN-MiNTA.mkv"
          : "Kitalalt.Film.2024.2160p.WEB-DL.HUN-PROBA.mkv",
        size: total,
        done: total,
      },
      { path: "Hungarian.srt", size: 82 * 1024, done: 82 * 1024 },
    ],
  };
}

function demoPlaybacks(): Schemas["PlaybacksView"] {
  return {
    playing: [
      {
        user: "Anna",
        torrent: "Kitalalt.Film.2024.2160p.WEB-DL.HUN-PROBA",
        file: "Kitalalt.Film.2024.2160p.WEB-DL.HUN-PROBA.mkv",
        started_at: minsAgo(28),
        progress: 0.42,
      },
    ],
    watched: [
      {
        user: "Bence",
        torrent: "Kitalalt.Sorozat.S01.1080p.WEB-DL.HUN-PROBA",
        file: "Kitalalt.Sorozat.S01E03.1080p.WEB-DL.HUN-PROBA.mkv",
        watched_at: minsAgo(95),
      },
      {
        user: "Bence",
        torrent: "Kitalalt.Sorozat.S01.1080p.WEB-DL.HUN-PROBA",
        file: "Kitalalt.Sorozat.S01E02.1080p.WEB-DL.HUN-PROBA.mkv",
        watched_at: minsAgo(60 * 5),
      },
      {
        user: "Anna",
        torrent: "A.Kek.Vilagitotorony.2024.1080p.BluRay.HUN-MiNTA",
        file: "A.Kek.Vilagitotorony.2024.1080p.BluRay.HUN-MiNTA.mkv",
        watched_at: minsAgo(60 * 26),
      },
      {
        user: "Bence",
        torrent: "Kitalalt.Sorozat.S01.1080p.WEB-DL.HUN-PROBA",
        file: "Kitalalt.Sorozat.S01E01.1080p.WEB-DL.HUN-PROBA.mkv",
        watched_at: minsAgo(60 * 48),
      },
      {
        user: "Anna",
        torrent: "Esti.Mese.2023.2160p.WEB-DL.DV.HUN-MiNTA",
        file: "Esti.Mese.2023.2160p.WEB-DL.DV.HUN-MiNTA.mkv",
        watched_at: minsAgo(60 * 24 * 4),
      },
      {
        user: "Bence",
        torrent: "Urutazas.S02.1080p.BluRay.HUN-PROBA",
        file: "Urutazas.S02E06.1080p.BluRay.HUN-PROBA.mkv",
        watched_at: minsAgo(60 * 24 * 6),
      },
      {
        user: "Bence",
        torrent: "Urutazas.S02.1080p.BluRay.HUN-PROBA",
        file: "Urutazas.S02E05.1080p.BluRay.HUN-PROBA.mkv",
        watched_at: minsAgo(60 * 24 * 8),
      },
      {
        user: "Anna",
        torrent: "Teli.Krimi.2022.1080p.BluRay.HUN-MiNTA",
        file: "Teli.Krimi.2022.1080p.BluRay.HUN-MiNTA.mkv",
        watched_at: minsAgo(60 * 24 * 12),
      },
      {
        user: "Anna",
        torrent: "Nyari.Dokumentum.2021.1080p.WEB-DL.HUN-PROBA",
        file: "Nyari.Dokumentum.2021.1080p.WEB-DL.HUN-PROBA.mkv",
        watched_at: minsAgo(60 * 24 * 19),
      },
      {
        user: "Bence",
        torrent: "Urutazas.S02.1080p.BluRay.HUN-PROBA",
        file: "Urutazas.S02E04.1080p.BluRay.HUN-PROBA.mkv",
        watched_at: minsAgo(60 * 24 * 25),
      },
      {
        user: "Anna",
        torrent: "Regi.Klasszikus.1999.1080p.BluRay.HUN-MiNTA",
        file: "Regi.Klasszikus.1999.1080p.BluRay.HUN-MiNTA.mkv",
        watched_at: minsAgo(60 * 24 * 42),
      },
    ],
  };
}

function demoVpn(): Schemas["VpnView"] {
  return {
    is_on: true,
    connected_since: minsAgo(60 * 14),
    problem: null,
    servers: [
      { id: "de-1", name: "Frankfurt #1", endpoint: "185.199.108.153:51820", is_active: true },
      { id: "ch-2", name: "Zurich #2", endpoint: "194.126.177.21:51820", is_active: false },
    ],
  };
}

function demoLog(url: URL): Schemas["LogLine"][] {
  const all: Schemas["LogLine"][] = [
    {
      at: minsAgo(60 * 14),
      level: "INFO",
      origin: "hunsource.startup",
      text: t("A HunSource elindult: http://192.168.1.10:7070"),
    },
    {
      at: minsAgo(60 * 14 - 1),
      level: "INFO",
      origin: "hunsource.vpn",
      text: t("A VPN csatlakozott: Frankfurt #1 (185.199.108.153)"),
    },
    {
      at: minsAgo(60 * 8),
      level: "INFO",
      origin: "hunsource.backup",
      text: t("Napi biztonsági mentés elkészült (320 KiB)."),
    },
    {
      at: minsAgo(60 * 8 - 1),
      level: "INFO",
      origin: "hunsource.retention",
      text: t("Napi takarítás kész: 2 torrent törölve, 3 még seedelés alatt marad."),
    },
    {
      at: minsAgo(42),
      level: "WARNING",
      origin: "hunsource.discovery",
      text: t("A BitHUmen válaszideje lassú volt (4,2 s), a többi tracker találatai megérkeztek."),
    },
    {
      at: minsAgo(28),
      level: "INFO",
      origin: "hunsource.playback",
      text: t("Lejátszás elindult: Anna – Kitalalt.Film.2024.2160p.WEB-DL.HUN-PROBA.mkv"),
    },
  ];
  const onlyProblems = url.searchParams.get("only_problems") === "true";
  const needle = (url.searchParams.get("search") ?? "").trim().toLowerCase();
  return all.filter((line) => {
    if (onlyProblems && line.level === "INFO") {
      return false;
    }
    return !needle || `${line.origin} ${line.text}`.toLowerCase().includes(needle);
  });
}

function json(body: unknown, status = 200): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: { "Content-Type": "application/json; charset=utf-8" },
  });
}

function handleGet(pathname: string, url: URL): Response | null {
  const routes: Record<string, () => unknown> = {
    "/web/session": (): Schemas["SessionView"] => ({
      user: ANNA,
      needs_setup: false,
      version: t("Bemutató"),
    }),
    "/web/users": (): Schemas["UserView"][] => [ANNA, BENCE],
    "/web/tracker-names": (): Schemas["TrackerName"][] => [
      { id: "ncore", name: "nCore" },
      { id: "majomparade", name: MAJOMPARADE },
      { id: "bithumen", name: "BitHUmen" },
    ],
    "/web/cards": demoCards,
    "/web/trackers": demoTrackers,
    "/web/torrents": demoTorrents,
    "/web/playbacks": demoPlaybacks,
    "/web/vpn": demoVpn,
    "/web/settings": (): Schemas["SettingsView"] => ({
      retention: { keep_days: 14, max_storage_gb: 200, cleanup_hour: 4 },
      limits: { download_mbps: null, upload_mbps: 80, max_connections: 300 },
      connection: { port: null, forwards_port: false, encryption: "allowed", utp: true },
      has_tmdb_key: true,
    }),
    "/web/https": (): Schemas["HttpsView"] => ({
      source: "local",
      port: 7443,
      problem: null,
      is_waiting: false,
      address: "https://192-168-1-10.local-ip.medicmobile.org:7443",
    }),
    "/web/backups": (): Schemas["Backup"][] => [
      { name: "hunsource-demo-today.zip", at: minsAgo(60 * 8), size: 320 * 1024 },
      { name: "hunsource-demo-yesterday.zip", at: minsAgo(60 * 32), size: 315 * 1024 },
    ],
    "/web/log": () => demoLog(url),
  };
  if (routes[pathname]) {
    return json(routes[pathname]());
  }
  if (/^\/web\/users\/[^/]+\/preferences$/.test(pathname)) {
    return json(demoPreferences());
  }
  const torrentMatch = pathname.match(/^\/web\/torrents\/([^/]+)$/);
  if (torrentMatch?.[1]) {
    return json(demoTorrentDetails(torrentMatch[1]));
  }
  return null;
}

export async function demoFetch(request: Request): Promise<Response> {
  const url = new URL(request.url, window.location.origin);
  if (request.method === "GET") {
    return handleGet(url.pathname, url) ?? json({ detail: "Not found" }, 404);
  }
  if (request.method === "POST" && url.pathname === "/web/cards/preview") {
    const draft = (await request.json()) as Schemas["CardDraft"];
    return json(renderPreview(draft));
  }
  if (request.method === "POST" && url.pathname === "/web/vpn/test") {
    const probe: Schemas["Probe"] = {
      address: "185.199.108.153",
      country: "DE",
      milliseconds: 34,
      own_address: "84.2.114.23",
    };
    return json(probe);
  }
  return json({ detail: t("Ez csak bemutató felület — a módosítások nem mentődnek el.") }, 403);
}
