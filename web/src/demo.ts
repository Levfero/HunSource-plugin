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

const ANNA: Schemas["ListedUser"] = {
  id: "1",
  name: "Anna",
  is_admin: true,
  can_log_in: true,
  max_streams: null,
  max_age: null,
  max_storage_gb: null,
  used_storage_bytes: Math.round(35.8 * GB),
  allowed_trackers: null,
  uses_cloud: true,
  addon_url: `${DEMO_HOST}/api/demo-anna-key/stremio/manifest.json`,
  last_active_at: minsAgo(2),
};

const BENCE: Schemas["ListedUser"] = {
  id: "2",
  name: "Bence",
  is_admin: false,
  can_log_in: false,
  max_streams: 2,
  max_age: 12,
  max_storage_gb: 50,
  used_storage_bytes: Math.round(18.4 * GB),
  allowed_trackers: ["ncore"],
  uses_cloud: true,
  addon_url: `${DEMO_HOST}/api/demo-bence-key/stremio/manifest.json`,
  last_active_at: minsAgo(95),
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
    borrow_subtitles: false,
    preload_next: true,
    player_search: true,
    downloaded_catalog: false,
    show_storage: true,
    text_language: language,
    card: null,
  };
}

const RESOLUTION_BADGE =
  "{stream.resolution::replace('2160p','🟣 4K')::replace('1080p','🔵 Full HD')" +
  "::replace('720p','🟢 HD')::replace('576p','🟡 SD')::replace('480p','🟡 SD')::default('⚪ ?')}";

const CINEMA_RESOLUTION =
  "{stream.resolution::replace('2160p','🎬 4K')::replace('1080p','🎬 Full HD')" +
  "::replace('720p','🎬 HD')::replace('576p','🎬 SD')::replace('480p','🎬 SD')::default('🎬 ?')}";

const CLASSIC_STATE =
  '{service.cached[" | ⚡ {text.downloaded}"||"{stream.downloadProgress::exists[" | ⬇️ {stream.downloadProgress}{stream.lastUsed[" · 🕒 {text.lastUsed}"||""]}"||"{stream.lastUsed[" | 🕒 {text.lastUsed}"||""]}"]}"]}';

function demoCards(): Schemas["CardChoices"] {
  const presets: Schemas["PresetView"][] = [
    {
      id: "default",
      label: language === "en" ? "Standard" : "Alap",
      card: {
        name:
          '{stream.lastUsed["🕒 {text.lastUsed}"||""]}\n' +
          RESOLUTION_BADGE +
          "{? · {stream.visualTags::join(' ')}?}" +
          '{service.cached[" · ⚡ {text.downloaded}"||"{? · ⬇️ {stream.downloadProgress}?}"]}\n' +
          "────────────────",
        description:
          "🎬 {stream.filename}\n" +
          "{?🎥 {stream.quality}?}{? · {stream.encode::replace('x265','HEVC')::replace('x264','AVC')}?}{? · {stream.network}?}{? · {stream.editions::join(', ')}?}\n" +
          "{?🔊 {stream.flaggedLanguages::join(', ')}?}{? · {stream.audioTags::join(' ')}?}{? {stream.audioChannels::join(' ')}?}\n" +
          "{?💬 {stream.subtitles::join(', ')}?}\n" +
          '💾 {stream.size::sbytes2}{stream.seasonPack[" / {stream.folderSize::sbytes2}"||""]} · 👥 {stream.seeders}\n' +
          "🧲 {stream.trackers::join(', ')}{? · 🏷️ {stream.releaseGroup}?}",
      },
    },
    {
      id: "short",
      label: t("Tömör"),
      card: {
        name:
          RESOLUTION_BADGE +
          "{? {stream.visualTags::join(' ')}?}" +
          '{service.cached[" ⚡"||"{? ⬇️ {stream.downloadProgress}?}{stream.lastUsed[" 🕒"||""]}"]}',
        description:
          '{?{stream.languageEmojis::join(\' \')} · ?}{stream.hungarianSubtitles["💬 · "||""]}' +
          "{stream.size::sbytes2} · 👥 {stream.seeders} · {stream.trackers::join(', ')}",
      },
    },
    {
      id: "classic",
      label: t("Klasszikus"),
      card: {
        name: `{stream.resolution::default('?')}{? | {stream.visualTags::join(' ')}?}${CLASSIC_STATE}`,
        description:
          "🧲 {stream.trackers::join(', ')} | 👥 {stream.seeders} | 💾 {stream.size::sbytes2}\n" +
          "{?{stream.flaggedLanguages::join(', ')}?}" +
          '{stream.hungarianSubtitles[" | 💬 {text.hungarianSubtitles}"||""]}' +
          "{? | {stream.quality}?}{? | {stream.encode}?}" +
          "{? | {stream.audioTags::join(' ')}?}{? {stream.audioChannels::join(' ')}?}\n" +
          "📁 {stream.filename}",
      },
    },
    {
      id: "cinema",
      label: t("Mozi"),
      card: {
        name:
          `${CINEMA_RESOLUTION}{? · {stream.visualTags::join(' ')}?}\n` +
          '{service.cached["⚡ {text.downloaded}"||"{?⬇️ {stream.downloadProgress}?}"]}' +
          '{stream.lastUsed["{service.cached[" · "||"{stream.downloadProgress::exists[" · "||""]}"]}⭐ {text.lastUsed}"||""]}',
        description:
          "🎬 {stream.title}{? ({stream.year})?}{? · {stream.seasonEpisode::join('')}?}\n" +
          "{?🔊 {stream.flaggedLanguages::join(' · ')}?}" +
          '{stream.hungarianSubtitles[" · 💬 {text.hungarianSubtitles}"||""]}\n' +
          "{?🎞️ {stream.quality}?}{? · {stream.encode}?}{? · 🎧 {stream.audioTags::join(' ')}?}{? {stream.audioChannels::join(' ')}?}\n" +
          "💾 {stream.size::sbytes2} · 👥 {stream.seeders} · 🧲 {stream.trackers::join(', ')}",
      },
    },
  ];
  const fields: Schemas["FieldView"][] = [
    { name: "stream.resolution", meaning: t("Felbontás"), example: "2160p" },
    { name: "stream.quality", meaning: t("Forrás"), example: "WEB-DL" },
    { name: "stream.encode", meaning: t("Kódolás"), example: "x265" },
    { name: "stream.visualTags", meaning: t("HDR és Dolby Vision"), example: "DV" },
    { name: "stream.audioTags", meaning: t("Hang formátuma"), example: "Atmos" },
    { name: "stream.audioChannels", meaning: t("Hangcsatornák"), example: "5.1" },
    { name: "stream.flaggedLanguages", meaning: t("A hang nyelvei zászlóval"), example: `🇭🇺 ${t("Magyar")}` },
    { name: "stream.subtitles", meaning: t("A feliratok nyelvei"), example: t("Magyar") },
    { name: "stream.title", meaning: t("Cím"), example: "A Kek Vilagitotorony" },
    { name: "stream.year", meaning: t("Év"), example: "2024" },
    { name: "stream.seasonEpisode", meaning: t("Évad és rész"), example: "S02, E05" },
    { name: "stream.filename", meaning: t("Fájlnév"), example: "Film.2024.mkv" },
    { name: "stream.size", meaning: t("Méret"), example: "24.6 GiB" },
    { name: "stream.seeders", meaning: t("Seederek száma"), example: "128" },
    { name: "stream.trackers", meaning: t("Trackerek"), example: "nCore, HunTorrent" },
    { name: "stream.releaseGroup", meaning: t("Kiadó csapat"), example: "MiNTA" },
    { name: "stream.network", meaning: t("Streamingszolgáltató"), example: "Netflix" },
    { name: "stream.editions", meaning: t("Különleges változat"), example: "Extended" },
    { name: "service.cached", meaning: t("Letöltve, vagy a TorBoxon megvan"), example: "true" },
    { name: "stream.downloadProgress", meaning: t("Letöltöttség (%)"), example: "42%" },
    { name: "stream.lastUsed", meaning: t("Ezt nézted legutóbb"), example: "true" },
  ];
  return { presets, fields };
}

type FieldValue = string | number | boolean | string[] | null;
type SampleValues = Record<string, FieldValue>;

function sampleStreams(lang: Schemas["Language"]): SampleValues[] {
  const hu = lang === "en" ? "Hungarian" : "Magyar";
  const en = lang === "en" ? "English" : "Angol";
  const jp = lang === "en" ? "Japanese" : "Jap\u00e1n";
  const sub = lang === "en" ? "Hungarian subtitles" : "Magyar felirat";
  const downloaded = lang === "en" ? "Downloaded" : "Let\u00f6ltve";
  const last = lang === "en" ? "Used last time" : "Legut\u00f3bb haszn\u00e1lt";
  return [
    {
      "stream.resolution": "2160p",
      "stream.quality": "WEB-DL",
      "stream.encode": "x265",
      "stream.visualTags": ["DV"],
      "stream.audioTags": ["Atmos"],
      "stream.audioChannels": ["5.1"],
      "stream.languages": [hu, en],
      "stream.flaggedLanguages": [`🇭🇺 ${hu}`, `🇬🇧 ${en}`],
      "stream.languageEmojis": ["🇭🇺", "🇬🇧"],
      "stream.languageCodes": ["HU", "EN"],
      "stream.subtitles": [hu, en],
      "stream.subtitleEmojis": ["🇭🇺", "🇬🇧"],
      "stream.hungarianSubtitles": true,
      "stream.title": "A Kek Vilagitotorony",
      "stream.year": "2024",
      "stream.releaseGroup": "MiNTA",
      "stream.network": "Netflix",
      "stream.editions": ["Extended"],
      "stream.seasonEpisode": [],
      "stream.seasonPack": false,
      "stream.filename":
        "A.Kek.Vilagitotorony.2024.Extended.2160p.NF.WEB-DL.DV.Atmos.5.1.H.265.HUN.ENG-MiNTA.mkv",
      "stream.folderName":
        "A.Kek.Vilagitotorony.2024.Extended.2160p.NF.WEB-DL.DV.Atmos.5.1.H.265.HUN.ENG-MiNTA",
      "stream.size": Math.round(24.61 * GB),
      "stream.folderSize": null,
      "stream.seeders": 128,
      "stream.trackers": ["nCore", "HunTorrent"],
      "stream.indexer": "nCore, HunTorrent",
      "stream.age": "10d",
      "stream.downloadProgress": "100%",
      "stream.lastUsed": false,
      "service.cached": true,
      "addon.name": "HunSource",
      "text.downloaded": downloaded,
      "text.lastUsed": last,
      "text.hungarianSubtitles": sub,
    },
    {
      "stream.resolution": "1080p",
      "stream.quality": "BluRay",
      "stream.encode": "x264",
      "stream.visualTags": [],
      "stream.audioTags": ["DTS"],
      "stream.audioChannels": ["5.1"],
      "stream.languages": [hu],
      "stream.flaggedLanguages": [`🇭🇺 ${hu}`],
      "stream.languageEmojis": ["🇭🇺"],
      "stream.languageCodes": ["HU"],
      "stream.subtitles": [],
      "stream.subtitleEmojis": [],
      "stream.hungarianSubtitles": false,
      "stream.title": "Kisvarosi Mesek",
      "stream.year": null,
      "stream.releaseGroup": "PELDA",
      "stream.network": null,
      "stream.editions": [],
      "stream.seasonEpisode": ["S02", "E05"],
      "stream.seasonPack": true,
      "stream.filename": "Kisvarosi.Mesek.S02E05.1080p.BluRay.DTS.5.1.x264.HUN-PELDA.mkv",
      "stream.folderName": "Kisvarosi.Mesek.S02.1080p.BluRay.DTS.5.1.x264.HUN-PELDA",
      "stream.size": Math.round(3.42 * GB),
      "stream.folderSize": Math.round(34.8 * GB),
      "stream.seeders": 41,
      "stream.trackers": ["nCore"],
      "stream.indexer": "nCore",
      "stream.age": "400d",
      "stream.downloadProgress": "42%",
      "stream.lastUsed": true,
      "service.cached": false,
      "addon.name": "HunSource",
      "text.downloaded": downloaded,
      "text.lastUsed": last,
      "text.hungarianSubtitles": sub,
    },
    {
      "stream.resolution": "1080p",
      "stream.quality": null,
      "stream.encode": null,
      "stream.visualTags": [],
      "stream.audioTags": [],
      "stream.audioChannels": [],
      "stream.languages": [jp],
      "stream.flaggedLanguages": [`🇯🇵 ${jp}`],
      "stream.languageEmojis": ["🇯🇵"],
      "stream.languageCodes": ["JA"],
      "stream.subtitles": [hu],
      "stream.subtitleEmojis": ["🇭🇺"],
      "stream.hungarianSubtitles": true,
      "stream.title": "Hoshi no Machi",
      "stream.year": null,
      "stream.releaseGroup": "Proba",
      "stream.network": null,
      "stream.editions": [],
      "stream.seasonEpisode": ["E13"],
      "stream.seasonPack": false,
      "stream.filename": "[Proba] Hoshi no Machi - 13 (1080p).mkv",
      "stream.folderName": "[Proba] Hoshi no Machi - 13 (1080p)",
      "stream.size": Math.round(1.31 * GB),
      "stream.folderSize": null,
      "stream.seeders": 7,
      "stream.trackers": [MAJOMPARADE],
      "stream.indexer": MAJOMPARADE,
      "stream.age": "2d",
      "stream.downloadProgress": null,
      "stream.lastUsed": false,
      "service.cached": false,
      "addon.name": "HunSource",
      "text.downloaded": downloaded,
      "text.lastUsed": last,
      "text.hungarianSubtitles": sub,
    },
    {
      "stream.resolution": null,
      "stream.quality": null,
      "stream.encode": null,
      "stream.visualTags": [],
      "stream.audioTags": [],
      "stream.audioChannels": [],
      "stream.languages": [],
      "stream.flaggedLanguages": [],
      "stream.languageEmojis": [],
      "stream.languageCodes": [],
      "stream.subtitles": [],
      "stream.subtitleEmojis": [],
      "stream.hungarianSubtitles": false,
      "stream.title": "regi film",
      "stream.year": null,
      "stream.releaseGroup": null,
      "stream.network": null,
      "stream.editions": [],
      "stream.seasonEpisode": [],
      "stream.seasonPack": false,
      "stream.filename": "regi film.avi",
      "stream.folderName": "regi film",
      "stream.size": Math.round(0.68 * GB),
      "stream.folderSize": null,
      "stream.seeders": 0,
      "stream.trackers": ["nCore"],
      "stream.indexer": "nCore",
      "stream.age": "3000d",
      "stream.downloadProgress": null,
      "stream.lastUsed": false,
      "service.cached": false,
      "addon.name": "HunSource",
      "text.downloaded": downloaded,
      "text.lastUsed": last,
      "text.hungarianSubtitles": sub,
    },
  ];
}

const SMALL_CAPS_FROM = "abcdefghijklmnopqrstuvwyzABCDEFGHIJKLMNOPQRSTUVWYZ";
const SMALL_CAPS_TO = "ᴀʙᴄᴅᴇꜰɢʜɪᴊᴋʟᴍɴᴏᴘǫʀꜱᴛᴜᴠᴡʏᴢᴀʙᴄᴅᴇꜰɢʜɪᴊᴋʟᴍɴᴏᴘǫʀꜱᴛᴜᴠᴡʏᴢ";

function hasFieldValue(value: FieldValue): boolean {
  return value !== null && value !== "" && (!Array.isArray(value) || value.length > 0);
}

function showFieldValue(value: FieldValue): string {
  if (value === null) {
    return "";
  }
  if (Array.isArray(value)) {
    return value.join(", ");
  }
  return String(value);
}

function formatBinaryBytes(bytes: number): string {
  const units = ["B", "KiB", "MiB", "GiB", "TiB"];
  let value = Math.abs(bytes);
  let unit = 0;
  while (value >= 1024 && unit < units.length - 1) {
    value /= 1024;
    unit += 1;
  }
  const rounded =
    unit === 0
      ? String(Math.round(value))
      : value >= 100
        ? value.toFixed(0)
        : value >= 10
          ? value.toFixed(1)
          : value.toFixed(2);
  return `${bytes < 0 ? "-" : ""}${rounded} ${units[unit]}`;
}

const TEXT_MODIFIERS: Record<string, (text: string, args: string[]) => string> = {
  replace: (text, [from, to]) => (from ? text.replaceAll(from, to ?? "") : text),
  remove: (text, args) => args.reduce((acc, part) => (part ? acc.replaceAll(part, "") : acc), text),
  upper: (text) => text.toUpperCase(),
  lower: (text) => text.toLowerCase(),
  smallcaps: (text) =>
    [...text]
      .map((ch) => {
        const i = SMALL_CAPS_FROM.indexOf(ch);
        return i >= 0 ? SMALL_CAPS_TO[i] : ch;
      })
      .join(""),
  translate: (text, [from, to]) => {
    const map = new Map([...(from ?? "")].map((ch, i) => [ch, [...(to ?? "")][i] ?? ch]));
    return [...text].map((ch) => map.get(ch) ?? ch).join("");
  },
};

function applyModifier(value: FieldValue, name: string, args: string[]): FieldValue {
  const lower = name.toLowerCase();
  if (lower === "default") {
    return hasFieldValue(value) ? value : (args[0] ?? "");
  }
  if (lower === "exists") {
    return hasFieldValue(value);
  }
  if (value === null) {
    return null;
  }
  if (lower === "join" && Array.isArray(value)) {
    return value.join(args[0] ?? ", ");
  }
  if ((lower === "sbytes2" || lower === "bytes") && typeof value === "number") {
    return formatBinaryBytes(value);
  }
  if (typeof value === "string") {
    const fn = TEXT_MODIFIERS[lower];
    return fn ? fn(value, args) : value;
  }
  return value;
}

function skipQuote(text: string, pos: number): number {
  const quote = text[pos];
  for (let i = pos + 1; i < text.length; i += 1) {
    if (text[i] === "\\" && i + 1 < text.length) {
      i += 1;
    } else if (text[i] === quote) {
      return i;
    }
  }
  return text.length - 1;
}

function isQuote(ch: string | undefined): boolean {
  return ch === "'" || ch === '"';
}

function splitTopLevel(text: string, sep: string): string[] {
  const parts: string[] = [];
  let start = 0;
  let depth = 0;
  for (let i = 0; i < text.length; i += 1) {
    const ch = text[i];
    if (isQuote(ch)) {
      i = skipQuote(text, i);
    } else if (ch === "{" || ch === "(" || ch === "[") {
      depth += 1;
    } else if (ch === "}" || ch === ")" || ch === "]") {
      depth = Math.max(0, depth - 1);
    } else if (depth === 0 && text.startsWith(sep, i)) {
      parts.push(text.slice(start, i));
      i += sep.length - 1;
      start = i + 1;
    }
  }
  parts.push(text.slice(start));
  return parts;
}

function findDelimited(text: string, openPos: number, open: string, close: string): number {
  let depth = 0;
  for (let i = openPos; i < text.length; i += 1) {
    if (isQuote(text[i])) {
      i = skipQuote(text, i);
    } else if (text.startsWith(open, i)) {
      depth += 1;
      i += open.length - 1;
    } else if (text.startsWith(close, i)) {
      depth -= 1;
      if (depth === 0) {
        return i;
      }
      i += close.length - 1;
    }
  }
  return -1;
}

function unquote(text: string): string {
  const trimmed = text.trim();
  if (trimmed.length >= 2 && isQuote(trimmed[0]) && trimmed.at(-1) === trimmed[0]) {
    return trimmed.slice(1, -1).replace(/\\(["'\\])/g, "$1");
  }
  return trimmed;
}

function findBranchStart(expr: string): number {
  let depth = 0;
  for (let i = 0; i < expr.length; i += 1) {
    const ch = expr[i];
    if (isQuote(ch)) {
      i = skipQuote(expr, i);
    } else if (ch === "(") {
      depth += 1;
    } else if (ch === ")") {
      depth = Math.max(0, depth - 1);
    } else if (ch === "[" && depth === 0) {
      return i;
    }
  }
  return -1;
}

function applyModifierSegment(value: FieldValue, mod: string): FieldValue {
  const open = mod.indexOf("(");
  if (open >= 0 && mod.endsWith(")")) {
    const args = splitTopLevel(mod.slice(open + 1, -1), ",").map(unquote);
    return applyModifier(value, mod.slice(0, open).trim(), args);
  }
  return applyModifier(value, mod, []);
}

function evalExpression(
  expr: string,
  sample: SampleValues,
  unknown: Set<string>,
): { text: string; present: boolean } {
  const bracketAt = findBranchStart(expr);
  const hasBranch = bracketAt >= 0 && expr.endsWith("]");
  const head = hasBranch ? expr.slice(0, bracketAt) : expr;
  const [key = "", ...mods] = splitTopLevel(head, "::").map((part) => part.trim());
  let value: FieldValue = null;
  if (key in sample) {
    value = sample[key] ?? null;
  } else {
    unknown.add(key);
  }
  for (const mod of mods) {
    value = applyModifierSegment(value, mod);
  }
  if (hasBranch) {
    const branches = splitTopLevel(expr.slice(bracketAt + 1, -1), "||").map(unquote);
    const truthy = typeof value === "boolean" ? value : hasFieldValue(value);
    const rendered = evalSegment(truthy ? (branches[0] ?? "") : (branches[1] ?? ""), sample, unknown);
    return { text: rendered.text, present: rendered.text.length > 0 };
  }
  const text = showFieldValue(value);
  return { text, present: hasFieldValue(value) && text.length > 0 };
}

function evalBrace(
  template: string,
  pos: number,
  sample: SampleValues,
  unknown: Set<string>,
): { text: string; next: number; missing: boolean } | null {
  if (template.startsWith("{?", pos)) {
    const end = findDelimited(template, pos, "{?", "?}");
    if (end < 0) {
      return null;
    }
    const inner = evalSegment(template.slice(pos + 2, end), sample, unknown);
    return { text: inner.allPresent ? inner.text : "", next: end + 2, missing: false };
  }
  const end = findDelimited(template, pos, "{", "}");
  if (end < 0) {
    return null;
  }
  const result = evalExpression(template.slice(pos + 1, end), sample, unknown);
  return { text: result.text, next: end + 1, missing: !result.present };
}

function evalSegment(
  template: string,
  sample: SampleValues,
  unknown: Set<string>,
): { text: string; allPresent: boolean } {
  let out = "";
  let allPresent = true;
  for (let i = 0; i < template.length; ) {
    const step = template[i] === "{" ? evalBrace(template, i, sample, unknown) : null;
    if (step) {
      out += step.text;
      allPresent &&= !step.missing;
      i = step.next;
    } else {
      out += template[i];
      i += 1;
    }
  }
  return { text: out, allPresent };
}

function cleanLine(line: string): string {
  return line
    .trimEnd()
    .replace(/^(?:\s*[·|]\s*)+/, "")
    .replace(/(?:\s*[·|]\s*)+$/, "");
}

function renderTemplate(template: string, sample: SampleValues, unknown: Set<string>): string {
  return evalSegment(template, sample, unknown)
    .text.split("\n")
    .map(cleanLine)
    .filter((line) => line.trim().length > 0)
    .join("\n");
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

/** A speed that changes a little all the time, so that there is something to see on the chart. */
function lively(rate: number): number {
  const seconds = Date.now() / 1000;
  return Math.round(rate * (0.75 + 0.15 * Math.sin(seconds / 7) + 0.1 * Math.sin(seconds / 2.3 + rate)));
}

function demoTorrents(): Schemas["StorageView"] {
  return {
    free_space: Math.round(1.2 * 1024 ** 4),
    problem: null,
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
        owed_until: null,
        due_at: daysFromNow(14),
        in_use: true,
        size: Math.round(24.6 * GB),
        full_size: Math.round(24.6 * GB),
        uploaded: Math.round(4.2 * GB),
        peers: 6,
        download_rate: 0,
        upload_rate: lively(1.4 * MB),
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
        owed_until: daysFromNow(38 / 24),
        due_at: daysFromNow(14),
        in_use: true,
        size: Math.round(18.4 * GB),
        full_size: Math.round(44.0 * GB),
        uploaded: Math.round(1.1 * GB),
        peers: 9,
        download_rate: lively(6.8 * MB),
        upload_rate: lively(420 * 1024),
        started_by: "Bence",
      },
      {
        info_hash: "d4e5f60718293a4b5c6d7e8f901234567890abcd",
        name: "Kitalalt.Mese.2023.1080p.BluRay.HUN-PROBA",
        tracker: "nCore",
        page: "https://ncore.pro",
        watched_at: minsAgo(60 * 5),
        is_kept: false,
        is_whole: false,
        heeds_owed: true,
        is_owed: null,
        time_left: null,
        owed_until: null,
        due_at: daysFromNow(14),
        in_use: false,
        size: Math.round(5.8 * GB),
        full_size: Math.round(6.4 * GB),
        uploaded: Math.round(0.3 * GB),
        peers: 2,
        download_rate: 0,
        upload_rate: 0,
        started_by: "Anna",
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
        owed_until: null,
        due_at: null,
        in_use: false,
        size: Math.round(11.2 * GB),
        full_size: Math.round(11.2 * GB),
        uploaded: Math.round(19.8 * GB),
        peers: 3,
        download_rate: 0,
        upload_rate: lively(680 * 1024),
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
      trackers: [{ host: "t.ncore.sh", state: "works", message: "" }],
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
    trackers: [{ host: isKept ? "tracker.majomparade.eu" : "t.ncore.sh", state: "works", message: "" }],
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
    "/web/users": (): Schemas["ListedUser"][] => [ANNA, BENCE],
    "/web/tracker-names": (): Schemas["TrackerName"][] =>
      demoTrackers()
        .filter((tracker) => tracker.username !== null)
        .map(({ id, name }) => ({ id, name })),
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
      has_torbox_key: true,
      torbox_excluded: [],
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
