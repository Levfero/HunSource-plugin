// The whole interface in front of a pretended server.

import { QueryClientProvider } from "@tanstack/react-query";
import { cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, beforeEach, expect, test, vi } from "vitest";
import { queryClient } from "./api";
import { App } from "./app";

type Answer = { status?: number; body?: unknown };

const USER = {
  id: "1",
  name: "anna",
  is_admin: false,
  can_log_in: true,
  max_streams: null,
  max_age: null,
  max_storage_gb: null as number | null,
  used_storage_bytes: 0,
  allowed_trackers: null as string[] | null,
  uses_cloud: true,
  addon_url: "http://szerver/api/kulcs/stremio/manifest.json",
};
const PREFERENCES = {
  languages: ["hun"],
  resolutions: [2160, 1080],
  order: ["language", "resolution", "seeders"],
  sources: ["Remux", "BluRay", "WEB-DL"],
  pictures: ["DV", "HDR", "SDR"],
  sounds: ["Atmos"],
  trackers: [],
  hidden_sources: [],
  hidden_codecs: [],
  hide_hdr: false,
  hide_3d: false,
  min_seeders: 0,
  max_size_gb: null,
  max_per_resolution: null,
  borrow_subtitles: false,
  preload_next: true,
  player_search: true,
  downloaded_catalog: true,
  show_storage: true,
  text_language: "hu",
};
const GB = 1024 ** 3;
const HOUR = 3600 * 1000;
const TORRENT = {
  info_hash: "abc",
  name: "Egy.Film.2024",
  tracker: "nCore",
  page: "https://ncore.pro/torrents.php?action=details&id=1",
  is_whole: false,
  heeds_owed: true,
  is_owed: null as boolean | null,
  time_left: null as string | null,
  owed_until: null as string | null,
  due_at: null as string | null,
  watched_at: "2026-01-01T10:00:00Z",
  in_use: false,
  is_kept: false,
  size: 1024 ** 3,
  full_size: 2 * 1024 ** 3,
  uploaded: 0,
  peers: 0,
  download_rate: 0,
  upload_rate: 0,
  started_by: null as string | null,
};

let answers: Record<string, (body: unknown) => Answer>;
let requests: { what: string; body: unknown }[];

beforeEach(() => {
  requests = [];
  answers = { "GET /web/session": () => session(USER) };
  vi.stubGlobal("fetch", async (request: Request) => {
    const url = new URL(request.url);
    const what = `${request.method} ${url.pathname}${url.search}`;
    const text = await request.text();
    const body = text ? JSON.parse(text) : undefined;
    if (request.method !== "GET") {
      expect(request.headers.get("X-HunSource")).toBe("1");
      requests.push({ what, body });
    }
    const answer = answers[what]?.(body) ?? { status: 404, body: { detail: `Nincs ilyen: ${what}` } };
    const status = answer.status ?? (answer.body === undefined ? 204 : 200);
    return new Response(status === 204 ? null : JSON.stringify(answer.body), { status });
  });
  // jsdom has no layout. Newer browsers return a promise here.
  vi.stubGlobal("scrollTo", async () => {});
  // Nor does it know modal dialogs.
  HTMLDialogElement.prototype.showModal = function () {
    this.open = true;
  };
  HTMLDialogElement.prototype.close = function () {
    this.open = false;
  };
});

afterEach(() => {
  cleanup();
  queryClient.clear();
  window.location.hash = "";
  vi.unstubAllGlobals();
});

function session(user: typeof USER | null, needs_setup = false): Answer {
  return { body: { user, needs_setup, version: "1.2.3" } };
}

function open(path = "/") {
  window.location.hash = path;
  render(
    <QueryClientProvider client={queryClient}>
      <App />
    </QueryClientProvider>,
  );
}

const DETAILS = {
  files: [
    { path: "Egy.Film.2024/film.mkv", size: 1000, done: 999 },
    { path: "Egy.Film.2024/ures.txt", size: 0, done: 0 },
  ],
  piece_size: 1024 ** 2,
  pieces: 4,
  pieces_done: 2,
  downloaded: 2 * 1024 ** 3,
  uploaded: 1024 ** 3,
  added_at: "2026-01-01T10:00:00Z",
  seeding_seconds: 27 * 3600,
  connected_seeders: 3,
  connected_downloaders: 1,
  all_seeders: 14,
  all_downloaders: null,
  next_announce_seconds: 600,
  trackers: [{ host: "t.ncore.sh", state: "fails", message: "unregistered torrent" }],
};

/** The page of the torrents, for an admin. */
function openTorrents(torrents: object[], free_space = 1) {
  answers["GET /web/session"] = () => session({ ...USER, is_admin: true });
  answers["GET /web/torrents"] = () => ({ body: { torrents, free_space } });
  open("/torrentek");
}

async function openTorrent(name = TORRENT.name) {
  const row = (await screen.findByText(name)).closest("details") as HTMLDetailsElement;
  row.open = true;
  fireEvent(row, new Event("toggle")); // jsdom does not send it
}

function openTab(name: string) {
  fireEvent.click(screen.getByRole("tab", { name }));
}

function click(name: string) {
  fireEvent.click(screen.getByRole("button", { name }));
}

test("a visitor has to log in, and a wrong password is explained", async () => {
  let user: typeof USER | null = null;
  answers["GET /web/session"] = () => session(user);
  answers["POST /web/session"] = (body) => {
    if ((body as { password: string }).password !== "titok") {
      return { status: 401, body: { detail: "Hibás felhasználónév vagy jelszó." } };
    }
    user = USER;
    return {};
  };
  open();
  fireEvent.change(await screen.findByLabelText("Felhasználónév"), { target: { value: "anna" } });
  fireEvent.change(screen.getByLabelText("Jelszó"), { target: { value: "rossz" } });
  click("Belépés");
  expect((await screen.findByRole("alert")).textContent).toContain("Hibás felhasználónév");
  fireEvent.change(screen.getByLabelText("Jelszó"), { target: { value: "titok" } });
  click("Belépés");
  expect(await screen.findByDisplayValue(USER.addon_url)).toBeTruthy();
});

test("the first visitor creates the administrator", async () => {
  answers["GET /web/session"] = () => session(null, true);
  open();
  expect(await screen.findByRole("button", { name: "Létrehozás" })).toBeTruthy();
});

test("the pages of the administrator are hidden from the others", async () => {
  open("/torrentek");
  expect(await screen.findByRole("heading", { name: "Lejátszó" })).toBeTruthy();
  expect(screen.queryByRole("link", { name: "Torrentek" })).toBeNull();
});

test("going from one page to another", async () => {
  open();
  fireEvent.click(await screen.findByRole("link", { name: "Fiókom" }));
  expect(await screen.findByRole("heading", { name: "Fiókom" })).toBeTruthy();
});

test("the login page comes back when the session is over", async () => {
  let isOver = false;
  answers["GET /web/session"] = () => session(isOver ? null : USER);
  answers["PUT /web/users/1/password"] = () => {
    isOver = true;
    return { status: 401, body: { detail: "Jelentkezz be." } };
  };
  open("/fiok");
  fireEvent.change(await screen.findByLabelText("Jelenlegi jelszó"), { target: { value: "régi jelszó" } });
  fireEvent.change(screen.getByLabelText("Új jelszó"), { target: { value: "új jelszó" } });
  click("Mentés");
  expect(await screen.findByRole("heading", { name: "Bejelentkezés" })).toBeTruthy();
});

test("preferences are saved in the order they were put in", async () => {
  let saved: unknown = PREFERENCES;
  answers["GET /web/users/1/preferences"] = () => ({ body: saved });
  answers["PUT /web/users/1/preferences"] = (body) => {
    saved = body;
    return { body };
  };
  open("/lista");
  await screen.findByRole("heading", { name: "Sorrend" });
  expect(screen.queryByText("Mentetlen módosítások")).toBeNull();
  click("Seederek száma előrébb");
  click("+ Japán");
  click("Japán előrébb");
  click("4K (2160p) elvétele");
  fireEvent.click(screen.getByLabelText("DVD"));
  fireEvent.change(screen.getByLabelText("A lejátszó szövegeinek nyelve"), { target: { value: "en" } });
  expect(screen.getByText("Mentetlen módosítások")).toBeTruthy();
  click("Mentés");
  await screen.findByRole("status");
  expect(screen.queryByText("Mentetlen módosítások")).toBeNull();
  expect(requests).toEqual([
    {
      what: "PUT /web/users/1/preferences",
      body: {
        ...PREFERENCES,
        order: ["language", "seeders", "resolution"],
        languages: ["jpn", "hun"],
        resolutions: [1080],
        hidden_sources: ["DVD"],
        text_language: "en",
      },
    },
  ]);
});

test("a torrent that has to be seeded is only deleted after a second question", async () => {
  let torrents = [TORRENT];
  const address = "DELETE /web/torrents/abc?confirmed=";
  answers["GET /web/session"] = () => session({ ...USER, is_admin: true });
  answers["GET /web/torrents"] = () => ({ body: { torrents, free_space: 5 * 1024 ** 4 } });
  answers[`${address}false`] = () => ({ status: 409, body: { detail: "Ezt még seedelni kell." } });
  answers[`${address}true`] = () => {
    torrents = [];
    return {};
  };
  open("/torrentek");
  await openTorrent();
  expect(screen.getByRole("img", { name: "Letöltve: 50%" }).textContent).toBe("50%");
  click("Törlés");
  expect(requests).toEqual([]);
  fireEvent.click(screen.getAllByRole("button", { name: "Törlés" }).at(-1) as HTMLElement);
  await screen.findByText("Ezt még seedelni kell.");
  click("Törlés mégis");
  await waitFor(() => expect(screen.queryByText("Egy.Film.2024")).toBeNull());
  expect(requests.map((request) => request.what)).toEqual([`${address}false`, `${address}true`]);
});

test.each([
  [
    { is_owed: true, time_left: "1 nap 2 óra" },
    5,
    "Seedelni kell még: 1 nap 2 óra. Utána törlődik, de legkorábban 5 nap múlva.",
  ],
  [{ is_owed: true }, -1, "A tracker szerint még seedelni kell. Utána törlődik."],
  [{ is_owed: false }, 5, "Már nem kell seedelni. Törlődik: 5 nap múlva."],
  [{ is_owed: false }, -1, "Már nem kell seedelni. Hamarosan törlődik."],
  [{ is_owed: false }, null, "Már nem kell seedelni. Nincs kitűzve, hogy mikor törlődjön."],
  [
    { heeds_owed: false },
    5,
    "A hit and run figyelése ki van kapcsolva ennél a trackernél. Törlődik: 5 nap múlva.",
  ],
  [{ is_kept: true }, 5, "Még nem tudni, hogy meddig kell seedelni. Megtartod, ezért magától nem törlődik."],
])("the page tells what will happen to a torrent: %j, %s", async (change, days, expected) => {
  const due_at = days === null ? null : new Date(Date.now() + days * 24 * 3600 * 1000).toISOString();
  answers["GET /web/session"] = () => session({ ...USER, is_admin: true });
  answers["GET /web/torrents"] = () => ({
    body: { torrents: [{ ...TORRENT, due_at, ...change }], free_space: 1 },
  });
  open("/torrentek");
  await openTorrent();
  expect(await screen.findByText(expected)).toBeTruthy();
  expect(screen.getByRole("link", { name: "Megnyitás a trackeren" }).getAttribute("href")).toBe(TORRENT.page);
});

type Row = Partial<Omit<typeof TORRENT, "due_at" | "owed_until">> & { due_at?: number; owed_until?: number };

/** The torrent in the list, with these changes. The end of the seeding and the deletion are in hours from now. */
async function openRow({ due_at, owed_until, ...change }: Row) {
  const at = (hours: number) => new Date(Date.now() + hours * HOUR + 1000).toISOString();
  const ends = {
    due_at: due_at === undefined ? null : at(due_at),
    owed_until: owed_until === undefined ? null : at(owed_until),
  };
  const torrent = { ...TORRENT, watched_at: at(-12), ...ends, ...change };
  openTorrents([torrent]);
  return (await screen.findByText(TORRENT.name)).closest("summary") as HTMLElement;
}

test.each([
  [
    { is_owed: true, owed_until: 35.6, due_at: 72 },
    "owed",
    "Seedelni kell: 1 nap 11 óra",
    "törlés 3 nap múlva",
  ],
  [{ is_owed: true, owed_until: 35.6, due_at: 12 }, "owed", "Seedelni kell: 1 nap 11 óra", "utána törlődik"],
  [
    { is_owed: true, time_left: "sokáig", due_at: 12 },
    "owed",
    "Seedelni kell: sokáig",
    "törlés legkorábban 12 óra múlva",
  ],
  [{ is_owed: true, due_at: -1 }, "owed", "Még seedelni kell", "utána törlődik"],
  [{ is_owed: true, is_kept: true, owed_until: 5, due_at: 72 }, "kept", "Megtartom", ""],
  [{ is_owed: null, due_at: 72 }, "unknown", "Még nem tudni", "törlés legkorábban 3 nap múlva"],
  [{ is_owed: null, heeds_owed: false, due_at: 72 }, "due", "Magától törlődik", "törlés 3 nap múlva"],
  [{ is_owed: false, due_at: -1 }, "due", "Magától törlődik", "hamarosan törlődik"],
  [{ is_owed: false }, "manual", "Kézzel törölhető", ""],
])("a closed row tells the fate of a torrent: %j", async (change, fate, label, deletion) => {
  const row = await openRow(change);
  expect(row.querySelector(".ends")?.textContent).toBe(label + deletion);
  expect(row.querySelector(`.key.${fate}`)).toBeTruthy();
});

test.each<[Row, Record<string, number>, string]>([
  [{ is_owed: true, owed_until: 36, due_at: 72 }, { passed: 12, owed: 36, due: 36 }, "owed"],
  [{ is_owed: true, owed_until: 36, due_at: 12 }, { passed: 12, owed: 36 }, "owed"], // not before that
  [{ is_owed: true, owed_until: 1.5 }, { passed: 12, owed: 1.5 }, "owed"],
  [{ is_owed: true, time_left: "sokáig", due_at: 12 }, { passed: 12, owed: 12 }, "owed"], // not clear
  [{ is_owed: true, due_at: 12 }, { passed: 12, owed: 12 }, "owed"],
  [{ is_owed: null, due_at: 12 }, { passed: 12, unknown: 12 }, "unknown"],
  [{ is_owed: false, due_at: 36 }, { passed: 12, due: 36 }, "due"],
  [{ is_owed: true, is_kept: true, owed_until: 36, due_at: 99 }, { passed: 12, owed: 36 }, "owed"],
  [{ is_owed: false, is_kept: true, due_at: 99 }, {}, ""],
  [{ is_owed: true, due_at: -1 }, {}, ""],
])("the timeline is in proportion: %j", async (change, hours, now) => {
  const row = await openRow(change);
  const pieces = [...row.querySelectorAll<HTMLElement>(".fate > .parts .piece")];
  const all = Object.values(hours).reduce((total, one) => total + one, 0);
  expect(pieces.map((piece) => piece.classList[1])).toEqual(Object.keys(hours));
  for (const [index, part] of Object.values(hours).entries()) {
    expect(Number(pieces[index]?.style.flexGrow)).toBeCloseTo((part / all) * 100, 1);
  }
  expect([...row.querySelectorAll(".now")].map((piece) => piece.classList[1])).toEqual(now ? [now] : []);
});

test.each([
  [{ size: 4 * GB, uploaded: GB }, "visszatöltve 25%", 0.25],
  [{ size: 4 * GB, uploaded: 0 }, "visszatöltve 0%", 0],
  [{ size: 4 * GB, uploaded: 6 * GB }, "visszatöltve 150%", 1],
  [{ size: 0, uploaded: 0 }, undefined, undefined],
])("a row tells how much was given back: %j", async (change, label, part) => {
  openTorrents([{ ...TORRENT, ...change }]);
  const row = (await screen.findByText(TORRENT.name)).closest("summary") as HTMLElement;
  expect(row.querySelector(".back .hint")?.textContent).toBe(label);
  expect(row.querySelector<HTMLProgressElement>(".back progress")?.position).toBe(part);
});

test.each<[Row, string, string[]]>([
  // By default a torrent only stays as long as it has to be seeded, so its own time is over by then.
  [
    { is_owed: true, owed_until: 36, due_at: -12 },
    "Seedelni kell még: 1 nap 12 óra. Utána törlődik.",
    ["Utoljára nézve", "Eddig kell seedelni"],
  ],
  [
    { is_owed: true, owed_until: 36, due_at: 12 },
    "Seedelni kell még: 1 nap 12 óra. Utána törlődik.",
    ["Utoljára nézve", "Eddig kell seedelni"],
  ],
  [
    { is_owed: true, owed_until: 36, due_at: 72 },
    "Seedelni kell még: 1 nap 12 óra. Utána törlődik, de legkorábban 3 nap múlva.",
    ["Utoljára nézve", "Eddig kell seedelni", "Legkorábbi törlés"],
  ],
  [
    { is_owed: null, due_at: -12 },
    "Még nem tudni, hogy meddig kell seedelni. Utána törlődik.",
    ["Utoljára nézve"],
  ],
  [{ is_owed: false, due_at: -1 }, "Már nem kell seedelni. Hamarosan törlődik.", ["Utoljára nézve"]],
])("an open torrent only has the dates that count: %j", async (change, text, dates) => {
  await openRow(change);
  await openTorrent();
  const milestones = document.querySelector(".stack .column") as HTMLElement;
  expect(milestones.querySelector("p")?.textContent).toBe(text);
  const names = [...milestones.querySelectorAll("li")].map((line) => line.childNodes[1]?.textContent);
  expect(names).toEqual(dates);
});

test("by the time of the deletion, what has to be seeded for longer comes later", async () => {
  const at = (hours: number) => new Date(Date.now() + hours * HOUR).toISOString();
  const torrents = [
    { ...TORRENT, info_hash: "a", name: "A", is_owed: true, due_at: at(-12), owed_until: at(100) },
    { ...TORRENT, info_hash: "b", name: "B", is_kept: true, due_at: at(-12) },
    { ...TORRENT, info_hash: "c", name: "C", is_owed: false, due_at: at(10) },
  ];
  openTorrents(torrents);
  await screen.findByText("A");
  fireEvent.change(screen.getByLabelText("Sorrend"), { target: { value: "due" } });
  const names = [...document.querySelectorAll(".torrents .what > strong")].map((name) => name.textContent);
  expect(names).toEqual(["C", "A", "B"]);
});

test("the list is divided by what will become of the torrents", async () => {
  let torrents = [
    { ...TORRENT, info_hash: "a", name: "A", is_owed: true },
    { ...TORRENT, info_hash: "b", name: "B", in_use: true, is_owed: false, due_at: "2026-01-01T10:00:00Z" },
    { ...TORRENT, info_hash: "c", name: "C", is_owed: true, is_kept: true, upload_rate: 1 },
  ];
  answers["GET /web/session"] = () => session({ ...USER, is_admin: true });
  answers["GET /web/torrents"] = () => ({ body: { torrents, free_space: 1 } });
  open("/torrentek");
  await screen.findByText("A");
  const names = () =>
    [...document.querySelectorAll(".torrents .what > strong")].map((name) => name.textContent);
  const tabs = () => screen.getAllByRole("tab").map((tab) => tab.textContent);
  expect(tabs()).toEqual([
    "Mindegyik3",
    "Még seedelni kell1",
    "Magától törlődik1",
    "Megtartom1",
    "Éppen forgalmaz2",
  ]);
  for (const [tab, expected] of [
    ["Még seedelni kell1", "A"],
    ["Magától törlődik1", "B"],
    ["Éppen forgalmaz2", "BC"], // one is watched, the other one is seeding
    ["Megtartom1", "C"],
  ] as const) {
    openTab(tab);
    expect(names().join("")).toBe(expected);
  }

  // The chosen tab does not disappear from under the visitor, the others do.
  torrents = [{ ...TORRENT, is_owed: false }];
  await queryClient.invalidateQueries();
  await waitFor(() => expect(tabs()).toEqual(["Mindegyik1", "Kézzel törölhető1", "Megtartom0"]));
  expect(names()).toEqual([]);
  openTab("Mindegyik1");
  expect(names()).toEqual([TORRENT.name]);
  expect(tabs()).toEqual(["Mindegyik1", "Kézzel törölhető1"]);
});

test.each([
  [{ size: GB }, "part", "Részben letöltve", "↓ 1 GiB / 2 GiB", "↑ 0 KiB"],
  [{ size: GB, upload_rate: 1024 }, "part", "Részben letöltve", "↓ 1 GiB / 2 GiB", "↑ 0 KiB · 1 KiB/s"],
  [
    { size: GB, download_rate: 2048, uploaded: GB },
    "loading",
    "Letöltés alatt",
    "↓ 1 GiB / 2 GiB · 2 KiB/s",
    "↑ 1 GiB",
  ],
  [{ size: GB, in_use: true }, "loading", "Letöltés alatt", "↓ 1 GiB / 2 GiB · 0 KiB/s", "↑ 0 KiB"],
  [{ size: GB, is_whole: true }, "loading", "Letöltés alatt", "↓ 1 GiB / 2 GiB · 0 KiB/s", "↑ 0 KiB"],
  [
    { size: 2 * GB, in_use: true, is_whole: true, uploaded: 3 * GB },
    "loaded",
    "Letöltve",
    "↓ 2 GiB",
    "↑ 3 GiB",
  ],
])("the tags of a row are its tracker, and what was moved: %j", async (change, kind, word, down, up) => {
  openTorrents([{ ...TORRENT, ...change }]);
  const row = (await screen.findByText(TORRENT.name)).closest("summary") as HTMLElement;
  const tags = [...row.querySelectorAll<HTMLElement>(".tag")];
  expect(tags.map((tag) => tag.textContent)).toEqual(["nCore", down, up]);
  expect(tags[0]?.style.color).toBeTruthy();
  expect(tags[1]?.classList.contains(kind)).toBe(true);
  expect(within(tags[1] as HTMLElement).getByRole("img", { name: word })).toBeTruthy();
  expect(within(tags[2] as HTMLElement).getByRole("img", { name: "Feltöltve" })).toBeTruthy();
  expect(tags[2]?.classList.contains("up")).toBe(up.endsWith("/s")); // only green while it goes
});

test("every tracker has its own colour in the rows, and can be searched for", async () => {
  const torrents = [
    { ...TORRENT, info_hash: "a", name: "A" },
    { ...TORRENT, info_hash: "b", name: "B", tracker: "Majomparádé" },
    { ...TORRENT, info_hash: "c", name: "C" },
    { ...TORRENT, info_hash: "d", name: "D", tracker: "" },
  ];
  openTorrents(torrents);
  await screen.findByText("A");
  const tags = () => [...document.querySelectorAll<HTMLElement>("summary .tinted")];
  const [one, other, third, ...others] = tags().map(({ style }) => style.color);
  expect(one).not.toBe(other);
  expect(third).toBe(one);
  expect(others).toEqual([]); // the last one has no tracker
  fireEvent.change(screen.getByLabelText("Keresés"), { target: { value: "majom" } });
  expect(tags().map((tag) => tag.textContent)).toEqual(["Majomparádé"]);
});

test("the tabs can be changed from the keyboard", async () => {
  openTorrents([TORRENT]);
  await openTorrent();
  const chosen = () => {
    const [tab, ...others] = within(screen.getByRole("tablist", { name: TORRENT.name })).getAllByRole("tab", {
      selected: true,
    });
    expect(others).toEqual([]);
    return tab as HTMLElement;
  };
  expect(chosen().textContent).toBe("Áttekintés");
  for (const [key, expected] of [
    ["ArrowRight", "Fájlok"],
    ["ArrowLeft", "Áttekintés"],
    ["ArrowLeft", "Részletek"],
    ["ArrowRight", "Áttekintés"],
    ["a", "Áttekintés"],
  ] as const) {
    fireEvent.keyDown(chosen(), { key });
    expect(chosen().textContent).toBe(expected);
    if (key !== "a") {
      expect(document.activeElement).toBe(chosen());
    }
  }
});

test("the page shows what takes the space, and the traffic", async () => {
  const torrents = [
    { ...TORRENT, info_hash: "a", name: "A", size: 2 * GB, is_owed: true, download_rate: 2048 },
    { ...TORRENT, info_hash: "b", name: "B", size: GB, upload_rate: 1024, is_owed: false },
    { ...TORRENT, info_hash: "c", name: "C", size: 3 * GB, is_kept: true },
  ];
  openTorrents(torrents, 6 * GB);
  const card = (await screen.findByRole("heading", { name: "A lemezen" })).closest("section") as HTMLElement;
  expect(card.querySelector(".headline")?.textContent).toBe("6 GiB 3 torrent");
  expect([...card.querySelectorAll(".legend li")].map((line) => line.textContent)).toEqual([
    "Még seedelni kell2 GiB",
    "Kézzel törölhető1 GiB",
    "Megtartom3 GiB",
    "Szabad hely6 GiB",
  ]);
  const pieces = [...card.querySelectorAll<HTMLElement>(".piece")];
  expect(pieces.map((piece) => [piece.classList[1], piece.style.flexGrow])).toEqual([
    ["owed", expect.stringMatching(/^16\.6/)],
    ["manual", expect.stringMatching(/^8\.3/)],
    ["kept", "25"],
    ["free", "50"],
  ]);
  const traffic = screen.getByRole("heading", { name: "Forgalom" }).closest("section") as HTMLElement;
  const told = () => traffic.textContent;
  expect(told()).toBe("ForgalomLetöltés↓ 2 KiB/sFeltöltés↑ 1 KiB/s");

  // Then both change, and what was before can be pointed at.
  Object.assign(torrents[0] as object, { download_rate: 0 });
  Object.assign(torrents[1] as object, { upload_rate: 4096 });
  await queryClient.invalidateQueries();
  await waitFor(() => expect(told()).toBe("ForgalomLetöltés↓ 0 KiB/sFeltöltés↑ 4 KiB/s"));
  const [spark, ...others] = traffic.querySelectorAll("svg");
  expect(others).toEqual([]); // both are on one
  const line = (kind: string) => spark?.querySelector(`.${kind} polyline`)?.getAttribute("points");
  expect(line("down")).toBe("58,0.5 59,1");
  expect(line("up")).toBe("58,0.75 59,0");
  (spark as SVGSVGElement).getBoundingClientRect = () => ({ left: 0, width: 59 }) as DOMRect;
  fireEvent(spark as SVGSVGElement, new MouseEvent("pointermove", { bubbles: true, clientX: 58 }));
  expect(told()).toMatch(/^Forgalom[\d. ]+\d\d:\d\d:\d\dLetöltés↓ 2 KiB\/sFeltöltés↑ 1 KiB\/s$/); // when it was
});

test("the details of a torrent are only asked for when they are opened", async () => {
  let asked = 0;
  answers["GET /web/session"] = () => session({ ...USER, is_admin: true });
  answers["GET /web/torrents"] = () => ({ body: { torrents: [TORRENT], free_space: 1 } });
  answers["GET /web/torrents/abc"] = () => {
    asked += 1;
    return { body: DETAILS };
  };
  open("/torrentek");
  await screen.findByText(TORRENT.name);
  expect(asked).toBe(0);
  await openTorrent();
  expect(asked).toBe(0); // nor for the first tab
  openTab("Fájlok");
  expect((await screen.findByText("film.mkv")).closest(".meter")?.textContent).toBe("film.mkv99%, 1 KiB");
  expect(screen.getByRole("progressbar", { name: "ures.txt" }).getAttribute("value")).toBe("1");
  expect(screen.queryByText("Arány")).toBeNull();
  openTab("Részletek");
  expect((await screen.findByText("Visszatöltve")).closest(".meter")?.textContent).toBe(
    "Visszatöltve1 GiB / 2 GiB",
  );
  for (const text of ["0,5", "1 nap 3 óra", "3 (összesen 14)", "10 perc"]) {
    expect(screen.getByText(text)).toBeTruthy();
  }
  expect(screen.queryByText("film.mkv")).toBeNull();
  expect(screen.getByText(/unregistered torrent/).textContent).toContain("A tracker nem válaszol.");
});

test("a torrent that has just been started has not given anything back yet", async () => {
  answers["GET /web/torrents/abc"] = () => ({ body: { ...DETAILS, downloaded: 0, uploaded: 0 } });
  openTorrents([{ ...TORRENT, size: 0 }]);
  await screen.findByText(TORRENT.name);
  await openTorrent();
  openTab("Részletek");
  const bar = await screen.findByRole("progressbar", { name: "Visszatöltve" });
  expect(bar.getAttribute("value")).toBe("0");
});

test("torrents can be kept only as long as they have to be seeded", async () => {
  answers["GET /web/session"] = () => session({ ...USER, is_admin: true });
  answers["GET /web/settings"] = () => ({
    body: {
      retention: { keep_days: 14, max_storage_gb: null, cleanup_hour: 4 },
      limits: { download_mbps: null, upload_mbps: null, max_connections: 300 },
      connection: { port: null, forwards_port: false, encryption: "allowed", utp: true },
      has_tmdb_key: false,
      has_torbox_key: false,
    },
  });
  answers["PUT /web/settings/retention"] = () => ({});
  open("/szerver");
  const card = within(
    (await screen.findByRole("heading", { name: "Tárhely" })).closest("section") as HTMLElement,
  );
  expect((card.getByLabelText("Napok száma") as HTMLInputElement).value).toBe("14");
  const hour = card.getByLabelText("A napi törlés ideje") as HTMLSelectElement;
  expect(hour.selectedOptions[0]?.textContent).toBe("04:00");
  fireEvent.click(card.getByLabelText(/^Csak amíg seedelni kell/));
  expect(card.queryByLabelText("Napok száma")).toBeNull();
  fireEvent.click(card.getByRole("button", { name: "Mentés" }));
  await card.findByRole("status");
  fireEvent.click(card.getByLabelText(/^Amíg kézzel nem törlöm/));
  fireEvent.click(card.getByRole("checkbox"));
  fireEvent.change(card.getByRole("spinbutton"), { target: { value: "500" } });
  fireEvent.change(hour, { target: { value: "5" } });
  fireEvent.click(card.getByRole("button", { name: "Mentés" }));
  await card.findByRole("status");
  expect(requests.map((request) => request.body)).toEqual([
    { keep_days: 0, max_storage_gb: null, cleanup_hour: 4 },
    { keep_days: null, max_storage_gb: 500, cleanup_hour: 5 },
  ]);
});

test("a tracker is only asked once, even if it refuses the login", async () => {
  const tracker = {
    id: "ncore",
    name: "nCore",
    has_two_factor: true,
    username: null,
    problem: null,
    whole_torrents: false,
    must_be_whole: false,
    heeds_owed: true,
    needs_cookie: false,
    site: "https://ncore.pro",
  };
  answers["GET /web/session"] = () => session({ ...USER, is_admin: true });
  answers["GET /web/trackers"] = () => ({ body: [tracker] });
  answers["PUT /web/trackers/ncore"] = () => ({ status: 401, body: { detail: "Az nCore nem fogadta el." } });
  open("/trackerek");
  // Until it is chosen, there is nothing about it but its name in the list.
  const list = await screen.findByLabelText("Melyik trackeren van fiókod?");
  expect(screen.queryByRole("link", { name: "nCore" })).toBeNull();
  fireEvent.change(list, { target: { value: "ncore" } });
  const siteLink = screen.getByRole("link", { name: "nCore" });
  expect(siteLink.getAttribute("href")).toBe("https://ncore.pro");
  expect(siteLink.getAttribute("target")).toBe("_blank");
  expect(siteLink.getAttribute("rel")).toBe("noreferrer");
  fireEvent.change(screen.getByLabelText("Felhasználónév"), { target: { value: "anna" } });
  fireEvent.change(screen.getByLabelText("Jelszó"), { target: { value: "rossz" } });
  click("Belépés és mentés");
  expect((await screen.findByRole("alert")).textContent).toBe("Az nCore nem fogadta el.");
  expect(requests).toEqual([
    {
      what: "PUT /web/trackers/ncore",
      body: { username: "anna", password: "rossz", totp_secret: null, cookie: null },
    },
  ]);
});

const TRACKER = {
  has_two_factor: false,
  problem: null,
  whole_torrents: false,
  must_be_whole: false,
  heeds_owed: true,
  needs_cookie: false,
};

test("a new tracker gets its card when its account is saved", async () => {
  const ncore = { ...TRACKER, id: "ncore", name: "nCore", username: "anna", site: "https://ncore.pro" };
  const insane = { ...TRACKER, id: "insane", name: "iNSANE", site: "https://newinsane.info" };
  let username: string | null = null;
  answers["GET /web/session"] = () => session({ ...USER, is_admin: true });
  answers["GET /web/trackers"] = () => ({ body: [{ ...insane, username }, ncore] });
  answers["PUT /web/trackers/insane"] = (body) => {
    username = (body as { username: string }).username;
    return {};
  };
  open("/trackerek");
  const list = await screen.findByLabelText<HTMLSelectElement>("Melyik trackeren van fiókod?");
  expect([...list.options].map((option) => option.text)).toEqual(["Válassz a listából…", "iNSANE"]);
  expect(screen.getAllByText(/^Fiók: /)).toHaveLength(1);

  fireEvent.change(list, { target: { value: "insane" } });
  click("Mégse");
  expect(screen.queryByLabelText("Felhasználónév")).toBeNull();
  fireEvent.change(list, { target: { value: "insane" } });
  fireEvent.change(screen.getByLabelText("Felhasználónév"), { target: { value: "bela" } });
  fireEvent.change(screen.getByLabelText("Jelszó"), { target: { value: "titok" } });
  click("Belépés és mentés");
  expect(await screen.findByText("Fiók: bela")).toBeTruthy();
  expect(screen.queryByLabelText("Melyik trackeren van fiókod?")).toBeNull(); // no other is left
});

test("where only a person can log in, the cookie of the browser is asked for", async () => {
  const tracker = {
    ...TRACKER,
    id: "huntorrent",
    name: "HunTorrent",
    username: "anna",
    problem: "Csak böngészőben lehet belépni.",
    needs_cookie: true,
    site: "https://huntorrent.org",
  };
  answers["GET /web/session"] = () => session({ ...USER, is_admin: true });
  answers["GET /web/trackers"] = () => ({ body: [tracker] });
  answers["PUT /web/trackers/huntorrent"] = () => ({});
  open("/trackerek");
  fireEvent.click(await screen.findByRole("button", { name: "Fiók módosítása" }));
  expect(screen.getByRole("link", { name: "huntorrent.org" }).getAttribute("href")).toBe(tracker.site);
  expect(screen.queryByLabelText("Jelszó")).toBeNull();
  fireEvent.change(screen.getByLabelText("Süti (Cookie)"), { target: { value: "sid=abc" } });
  click("Belépés és mentés");
  await waitFor(() => expect(requests).toHaveLength(1));
  expect(requests[0]).toEqual({
    what: "PUT /web/trackers/huntorrent",
    body: { username: "anna", password: "", totp_secret: null, cookie: "sid=abc" },
  });
});

test("a cookie can be given besides the password, for when that is refused", async () => {
  const site = "https://iptorrents.com";
  const tracker = { ...TRACKER, id: "iptorrents", name: "IPTorrents", username: "anna", site };
  answers["GET /web/session"] = () => session({ ...USER, is_admin: true });
  answers["GET /web/trackers"] = () => ({ body: [tracker] });
  answers["PUT /web/trackers/iptorrents"] = () => ({ status: 401, body: { detail: "Nem jó." } });
  open("/trackerek");
  fireEvent.click(await screen.findByRole("button", { name: "Fiók módosítása" }));
  fireEvent.change(screen.getByLabelText("Jelszó"), { target: { value: "titok" } });
  const wanted = screen.getByRole("checkbox", { name: /Tartaléknak a böngészőm sütijét/ });
  expect(screen.queryByLabelText("Süti (Cookie)")).toBeNull();
  fireEvent.click(wanted);
  fireEvent.change(screen.getByLabelText("Süti (Cookie)"), { target: { value: "sid=abc" } });
  click("Belépés és mentés");
  await screen.findByText("Nem jó.");
  fireEvent.click(wanted); // changed their mind
  click("Belépés és mentés");
  await waitFor(() => expect(requests).toHaveLength(2));
  expect(requests.map((request) => request.body)).toMatchObject([
    { password: "titok", cookie: "sid=abc" },
    { password: "titok", cookie: null },
  ]);
});

test("turning the VPN off has to be confirmed", async () => {
  const server = { id: "s1", name: "Budapest", endpoint: "1.2.3.4:51820", is_active: true };
  let is_on = false;
  answers["GET /web/session"] = () => session({ ...USER, is_admin: true });
  answers["GET /web/vpn"] = () => ({
    body: { is_on, servers: [server], problem: null, connected_since: is_on ? "2026-01-01T10:00:00Z" : null },
  });
  answers["PUT /web/vpn"] = (body) => {
    is_on = (body as { is_on: boolean }).is_on;
    return {};
  };
  open("/vpn");
  fireEvent.click(await screen.findByRole("button", { name: "Bekapcsolás" }));
  await screen.findByRole("heading", { name: "Bekapcsolva" });
  click("Kikapcsolás");
  expect(requests).toHaveLength(1);
  fireEvent.click(screen.getAllByRole("button", { name: "Kikapcsolás" }).at(-1) as HTMLElement);
  await screen.findByRole("heading", { name: "Kikapcsolva" });
  expect(requests.map((request) => request.body)).toEqual([{ is_on: true }, { is_on: false }]);
});

test("a VPN server can be added from its file", async () => {
  answers["GET /web/session"] = () => session({ ...USER, is_admin: true });
  answers["GET /web/vpn"] = () => ({
    body: { is_on: false, servers: [], problem: null, connected_since: null },
  });
  answers["POST /web/vpn/servers"] = () => ({});
  open("/vpn");
  const file = new File(["[Interface]"], "Budapest-35.conf");
  fireEvent.change(await screen.findByLabelText("Fájl"), { target: { files: [file] } });
  await screen.findByDisplayValue("Budapest-35");
  click("Hozzáadás");
  await screen.findByRole("status");
  expect(requests).toEqual([
    { what: "POST /web/vpn/servers", body: { name: "Budapest-35", config: "[Interface]" } },
  ]);
  expect((screen.getByLabelText("Vagy illeszd be a tartalmát") as HTMLTextAreaElement).value).toBe("");
});

const SERVER_SETTINGS = {
  retention: { keep_days: 14, max_storage_gb: null },
  limits: { download_mbps: null, upload_mbps: null, max_connections: 300 },
  connection: { port: null, forwards_port: false, encryption: "allowed", utp: true },
  has_tmdb_key: false,
  has_torbox_key: false,
};

test("the key of TorBox is saved from its card", async () => {
  let has_torbox_key = false;
  answers["GET /web/session"] = () => session({ ...USER, is_admin: true });
  answers["GET /web/settings"] = () => ({ body: { ...SERVER_SETTINGS, has_torbox_key } });
  answers["PUT /web/settings/torbox"] = () => {
    has_torbox_key = true;
    return {};
  };
  open("/szerver");
  const link = await screen.findByRole("link", { name: /A TorBox oldala/ });
  expect(link.getAttribute("target")).toBe("_blank");
  const card = within(link.closest("section") as HTMLElement);
  expect(card.getByText(/a TorBox azt is letölti a te trackerfiókoddal/)).toBeTruthy(); // before it is turned on
  fireEvent.change(card.getByLabelText("API-kulcs"), { target: { value: " kulcs " } });
  fireEvent.click(card.getByRole("button", { name: "Mentés" }));
  expect(await card.findByText("Aktív")).toBeTruthy();
  expect(requests).toEqual([{ what: "PUT /web/settings/torbox", body: { api_key: "kulcs" } }]);
});

test("TorBox downloads from every tracker that is not turned off", async () => {
  let torbox_excluded: string[] = [];
  answers["GET /web/session"] = () => session({ ...USER, is_admin: true });
  answers["GET /web/settings"] = () => ({
    body: { ...SERVER_SETTINGS, has_torbox_key: true, torbox_excluded },
  });
  answers["GET /web/tracker-names"] = () => ({
    body: [
      { id: "bithumen", name: "BitHUmen" },
      { id: "ncore", name: "nCore" },
    ],
  });
  answers["PUT /web/settings/torbox/excluded"] = (body) => {
    torbox_excluded = (body as { trackers: string[] }).trackers;
    return {};
  };
  open("/szerver");
  const nCore = () => screen.getByLabelText<HTMLInputElement>("nCore");
  fireEvent.click(await screen.findByLabelText("nCore"));
  await waitFor(() => expect(nCore().checked).toBe(false));
  expect(screen.getByLabelText<HTMLInputElement>("BitHUmen").checked).toBe(true);
  fireEvent.click(nCore());
  await waitFor(() => expect(nCore().checked).toBe(true));
  const what = "PUT /web/settings/torbox/excluded";
  expect(requests).toEqual([
    { what, body: { trackers: ["ncore"] } },
    { what, body: { trackers: [] } },
  ]);
});

test("turning HTTPS on shows the new address", async () => {
  const address = "https://192-168-1-2.local-ip.medicmobile.org:7443";
  let source = "off";
  answers["GET /web/session"] = () => session({ ...USER, is_admin: true });
  answers["GET /web/settings"] = () => ({ body: SERVER_SETTINGS });
  answers["GET /web/https"] = () => ({
    body: { source, port: 7443, problem: null, is_waiting: false, address },
  });
  answers["PUT /web/https"] = (body) => {
    source = (body as { source: string }).source;
    return {};
  };
  open("/szerver");
  fireEvent.click(await screen.findByRole("button", { name: "Bekapcsolás az otthoni hálózaton" }));
  expect(await screen.findByRole("link", { name: address })).toBeTruthy();
});

test("a free name is set up in the background", async () => {
  let is_waiting = false;
  answers["GET /web/session"] = () => session({ ...USER, is_admin: true });
  answers["GET /web/settings"] = () => ({ body: SERVER_SETTINGS });
  answers["GET /web/https"] = () => ({
    body: { source: is_waiting ? "name" : "off", port: 7443, problem: null, is_waiting, address: null },
  });
  answers["PUT /web/https/name"] = () => {
    is_waiting = true;
    return {};
  };
  open("/szerver");
  fireEvent.click(await screen.findByText("Saját név, ingyen"));
  fireEvent.change(screen.getByLabelText("Név"), { target: { value: "nevem.duckdns.org" } });
  fireEvent.change(screen.getByLabelText("Kulcs (token)"), { target: { value: "titok" } });
  fireEvent.change(screen.getByLabelText("A szerver helyi IP-címe"), { target: { value: "192.168.1.10" } });
  click("Név használata");
  await screen.findByText(/igénylése folyamatban/);
  expect(requests).toEqual([
    {
      what: "PUT /web/https/name",
      body: { host: "nevem.duckdns.org", token: "titok", ip: "192.168.1.10" },
    },
  ]);
});

test("a card can be chosen, written, loaded from a file and saved", async () => {
  const card = (name: string) => ({ name, description: "leírás" });
  answers["GET /web/users/1/preferences"] = () => ({ body: PREFERENCES });
  answers["PUT /web/users/1/preferences"] = (body) => ({ body });
  answers["GET /web/cards"] = () => ({
    body: {
      presets: [
        { id: "default", label: "Alap", card: card("alap") },
        { id: "short", label: "Tömör", card: card("tömör") },
      ],
      fields: [{ name: "stream.size", meaning: "A fájl mérete", example: "12" }],
    },
  });
  answers["POST /web/cards/preview"] = (body) => {
    const { name } = (body as { card: { name: string } }).card;
    return name.includes("hibás")
      ? { status: 400, body: { detail: "Hiba a sablonban." } }
      : { body: { examples: [{ name: `kép: ${name}`, description: "d" }], unknown: ["stream.nincs"] } };
  };
  const saved = () => requests.filter(({ what }) => what.startsWith("PUT")).at(-1)?.body;
  open("/lista");
  expect(await screen.findByText("kép: alap")).toBeTruthy();
  expect(screen.getByText(/üresen maradnak: stream.nincs/)).toBeTruthy();

  const look = screen.getByLabelText("Kinézet") as HTMLSelectElement;
  fireEvent.change(look, { target: { value: "short" } });
  expect(await screen.findByText("kép: tömör")).toBeTruthy();
  click("Mentés");
  await waitFor(() => expect(saved()).toEqual({ ...PREFERENCES, card: card("tömör") }));

  fireEvent.change(look, { target: { value: "custom" } });
  const name = (await screen.findByLabelText("Név")) as HTMLTextAreaElement;
  fireEvent.focus(name);
  name.setSelectionRange(0, 3);
  fireEvent.click(screen.getByRole("button", { name: "{stream.size}", hidden: true }));
  expect(name.value).toBe("{stream.size}ör");
  expect(look.value).toBe("custom");

  // The last good picture stays while the template is wrong.
  expect(await screen.findByText("kép: {stream.size}ör")).toBeTruthy();
  fireEvent.change(name, { target: { value: "hibás" } });
  expect((await screen.findByRole("alert")).textContent).toBe("Hiba a sablonban.");
  expect(screen.getByText("kép: {stream.size}ör")).toBeTruthy();

  const load = (text: string) =>
    fireEvent.change(screen.getByLabelText("Betöltés fájlból"), {
      target: { files: [new File([text], "formatter.json")] },
    });
  load('{"valami": 1}');
  expect(await screen.findByText(/Ez nem sablonfájl/)).toBeTruthy();
  load(JSON.stringify({ ...card("saját"), other: 1 }));
  await waitFor(() => expect(name.value).toBe("saját"));
  expect(screen.queryByText(/Ez nem sablonfájl/)).toBeNull();
  const file = screen.getByText("Mentés fájlba").getAttribute("href") ?? "";
  expect(JSON.parse(decodeURIComponent(file.slice(file.indexOf(",") + 1)))).toEqual(card("saját"));

  click("Vissza az alapra");
  expect(look.value).toBe("default");
  click("Mentés");
  await waitFor(() => expect(saved()).toEqual({ ...PREFERENCES, card: null }));
});

test("the order can be changed by dragging", async () => {
  answers["GET /web/users/1/preferences"] = () => ({ body: PREFERENCES });
  answers["PUT /web/users/1/preferences"] = (body) => ({ body });
  open("/lista");
  const title = await screen.findByRole("heading", { name: "Sorrend" });
  const order = within(title.closest("section") as HTMLElement);
  const row = (name: string) => order.getByText(name).closest("li") as HTMLElement;
  fireEvent.dragStart(row("Seederek száma"));
  fireEvent.dragEnter(row("Felbontás"));
  fireEvent.dragEnter(row("A hang nyelve"));
  fireEvent.dragEnd(row("Seederek száma"));
  fireEvent.dragEnter(row("Felbontás")); // nothing is held any more
  click("Mentés");
  await waitFor(() => expect(requests).toHaveLength(1));
  expect(requests[0]?.body).toMatchObject({ order: ["seeders", "language", "resolution"] });
});

test("the puli explains a setting until the visitor moves on", async () => {
  answers["GET /web/users/1/preferences"] = () => ({ body: PREFERENCES });
  open("/lista");
  const ask = await screen.findByRole("button", { name: "Segítség: Hogyan áll össze a sorrend?" });
  const explained = () => screen.queryByText(/fentről lefelé/);
  expect(explained()).toBeNull();
  fireEvent.click(ask);
  expect(explained()).toBeTruthy();
  fireEvent.pointerDown(explained() as HTMLElement); // e.g. to select some of the text
  expect(ask.getAttribute("aria-expanded")).toBe("true");
  fireEvent.keyDown(document, { key: "Escape" });
  expect(explained()).toBeNull();
  fireEvent.click(ask);
  fireEvent.pointerDown(document.body);
  expect(explained()).toBeNull();
  expect(requests).toEqual([]); // it stands in a form, but must not send it
});

test("the puli sleeps while nobody is watching anything", async () => {
  const film = { user: "anna", torrent: "t", file: "film.mkv" };
  let playing: object[] = [];
  answers["GET /web/session"] = () => session({ ...USER, is_admin: true });
  answers["GET /web/playbacks"] = () => ({
    body: { playing, watched: [{ ...film, file: "regi.mkv", watched_at: "2026-01-01T10:00:00Z" }] },
  });
  const picture = () => document.querySelector(".lounge img")?.className;
  open("/lejatszasok");
  expect(await screen.findByText("Most senki nem néz semmit.")).toBeTruthy();
  expect(picture()).toBe("puli idle");
  expect(screen.getByText("regi.mkv")).toBeTruthy();
  playing = [{ ...film, started_at: "2026-01-01T10:00:00Z", progress: 0.5 }];
  await queryClient.invalidateQueries();
  expect(await screen.findByText("film.mkv")).toBeTruthy();
  expect(picture()).toBe("puli watching");
  expect(screen.queryByText("Most senki nem néz semmit.")).toBeNull();
});

test("watch history can be filtered by text, user, and time period", async () => {
  const hoursAgo = (hours: number) => new Date(Date.now() - hours * 3_600_000).toISOString();
  answers["GET /web/session"] = () => session({ ...USER, is_admin: true });
  answers["GET /web/playbacks"] = () => ({
    body: {
      playing: [],
      watched: [
        { user: "anna", torrent: "Dune.2021", file: "Dune.2021.mkv", watched_at: hoursAgo(2) },
        { user: "bence", torrent: "Naruto.S01", file: "Naruto.S01E01.mkv", watched_at: hoursAgo(48) },
        { user: "anna", torrent: "Regi.Film", file: "Regi.Film.mkv", watched_at: hoursAgo(24 * 45) },
      ],
    },
  });
  open("/lejatszasok");
  expect(await screen.findByText("Dune.2021.mkv")).toBeTruthy();
  expect(document.querySelector("ul.list.scroll")).toBeTruthy();

  // Filter by user
  fireEvent.change(screen.getByLabelText("Felhasználó"), { target: { value: "bence" } });
  expect(screen.getByText("Naruto.S01E01.mkv")).toBeTruthy();
  expect(screen.queryByText("Dune.2021.mkv")).toBeNull();
  expect(screen.getByRole("status").textContent).toBe("1 találat");

  // Reset user, filter by time period (last 24 hours)
  fireEvent.change(screen.getByLabelText("Felhasználó"), { target: { value: "" } });
  fireEvent.change(screen.getByLabelText("Időszak"), { target: { value: "day" } });
  expect(screen.getByText("Dune.2021.mkv")).toBeTruthy();
  expect(screen.queryByText("Naruto.S01E01.mkv")).toBeNull();
  expect(screen.queryByText("Regi.Film.mkv")).toBeNull();

  // Reset period, filter by search text
  fireEvent.change(screen.getByLabelText("Időszak"), { target: { value: "all" } });
  fireEvent.change(screen.getByLabelText("Keresés"), { target: { value: "regi" } });
  expect(screen.getByText("Regi.Film.mkv")).toBeTruthy();
  expect(screen.queryByText("Dune.2021.mkv")).toBeNull();

  // Empty search result message
  fireEvent.change(screen.getByLabelText("Keresés"), { target: { value: "nincsilyen" } });
  expect(screen.getByText("Nincs ilyen bejegyzés.")).toBeTruthy();
});

test("only the groups with a page for the user are in the menu", async () => {
  answers["GET /web/users/1/preferences"] = () => ({ body: PREFERENCES });
  open("/lista");
  await screen.findByRole("heading", { name: "Sorrend" });
  const menu = within(screen.getByRole("navigation"));
  expect(menu.getAllByRole("link").map((link) => link.textContent)).toEqual([
    "Lejátszó",
    "Streamlista",
    "Eszköz párosítása",
    "Fiókom",
  ]);
  expect(menu.queryByRole("heading")).toBeNull(); // a single group needs no title
  expect(menu.getByRole("link", { name: "Streamlista" }).getAttribute("aria-current")).toBe("page");
});

test("the page says that the server is restarting until it is back", async () => {
  answers["GET /web/session"] = () => session({ ...USER, is_admin: true });
  answers["GET /web/settings"] = () => ({
    body: {
      retention: { keep_days: 14, max_storage_gb: null, cleanup_hour: 4 },
      limits: { download_mbps: null, upload_mbps: null, max_connections: 300 },
      connection: { port: null, forwards_port: false, encryption: "allowed", utp: true },
      has_tmdb_key: false,
      has_torbox_key: false,
    },
  });
  answers["GET /web/backups"] = () => ({ body: [] });
  answers["POST /web/restart"] = () => ({});
  open("/szerver");
  fireEvent.click(await screen.findByRole("button", { name: "Szerver újraindítása" }));
  fireEvent.click(await screen.findByRole("button", { name: "Újraindítás" }));
  expect(await screen.findByText("Újraindul, az oldal magától visszatér…")).toBeTruthy();
  expect(requests.map(({ what }) => what)).toEqual(["POST /web/restart"]);
});

test("backups can be made and downloaded", async () => {
  const backups = [{ name: "hunsource-1.zip", at: "2026-01-01T10:00:00Z", size: 2 * 1024 ** 2 }];
  answers["GET /web/session"] = () => session({ ...USER, is_admin: true });
  answers["GET /web/settings"] = () => ({
    body: {
      retention: { keep_days: 14, max_storage_gb: null, cleanup_hour: 4 },
      limits: { download_mbps: null, upload_mbps: null, max_connections: 300 },
      connection: { port: null, forwards_port: false, encryption: "allowed", utp: true },
      has_tmdb_key: false,
      has_torbox_key: false,
    },
  });
  answers["GET /web/backups"] = () => ({ body: backups });
  answers["POST /web/backups"] = () => {
    backups.unshift({ name: "hunsource-2.zip", at: new Date().toISOString(), size: 1024 ** 2 });
    return { status: 201, body: backups[0] };
  };
  open("/szerver");
  fireEvent.click(await screen.findByRole("button", { name: "Mentés most" }));
  expect(await screen.findByText("az imént")).toBeTruthy();
  const addresses = screen
    .getAllByRole("link", { name: "Letöltés" })
    .map((link) => link.getAttribute("href"));
  expect(addresses).toEqual(["/web/backups/hunsource-2.zip", "/web/backups/hunsource-1.zip"]);
});

test("a criterion has a list of its own only while it decides the order", async () => {
  answers["GET /web/users/1/preferences"] = () => ({ body: PREFERENCES });
  answers["PUT /web/users/1/preferences"] = (body) => ({ body });
  answers["GET /web/tracker-names"] = () => ({ body: [{ id: "ncore", name: "nCore" }] });
  open("/lista");
  const title = await screen.findByRole("heading", { name: "Sorrend" });
  const order = within(title.closest("section") as HTMLElement);
  const inOrder = (name: string) => fireEvent.click(order.getByRole("button", { name }));
  expect(screen.queryByRole("heading", { name: "Tracker" })).toBeNull();
  inOrder("+ Tracker");
  fireEvent.click(await screen.findByRole("button", { name: "+ nCore" }));
  for (const name of ["A hang nyelve", "Felbontás", "Seederek száma"]) {
    inOrder(`${name} elvétele`);
  }
  expect(order.queryByRole("button", { name: "Tracker elvétele" })).toBeNull(); // something has to decide
  fireEvent.click(screen.getByLabelText(/^3D/));
  click("Mentés");
  await waitFor(() => expect(requests).toHaveLength(1));
  expect(requests[0]?.body).toMatchObject({ order: ["tracker"], trackers: ["ncore"], hide_3d: true });
});

test("a single torrent can be downloaded as a whole", async () => {
  answers["GET /web/session"] = () => session({ ...USER, is_admin: true });
  answers["GET /web/torrents"] = () => ({ body: { torrents: [TORRENT], free_space: 1 } });
  answers["PUT /web/torrents/abc/whole"] = () => ({});
  open("/torrentek");
  await openTorrent();
  openTab("Fájlok");
  fireEvent.click(await screen.findByLabelText(/^Teljes letöltés/));
  await waitFor(() =>
    expect(requests).toEqual([{ what: "PUT /web/torrents/abc/whole", body: { is_on: true } }]),
  );
});

test("ignoring what has to be seeded needs a second thought, and stays visible", async () => {
  const tracker = {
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
  };
  answers["GET /web/session"] = () => session({ ...USER, is_admin: true });
  answers["GET /web/trackers"] = () => ({ body: [tracker] });
  answers["PUT /web/trackers/ncore/owed"] = (body) => {
    tracker.heeds_owed = (body as { count: boolean }).count;
    return {};
  };
  open("/trackerek");
  fireEvent.click(await screen.findByText("Hit and run"));
  click("Figyelés kikapcsolása");
  expect(requests).toEqual([]);
  expect(screen.getByText(/büntetést adhat/)).toBeTruthy();
  fireEvent.click(screen.getByRole("button", { name: "Kikapcsolás" }));
  expect(await screen.findByText(/még seedelned kellene\.$/)).toBeTruthy();
  fireEvent.click(screen.getByRole("button", { name: "Figyelés bekapcsolása" }));
  await waitFor(() => expect(requests.map(({ body }) => body)).toEqual([{ count: false }, { count: true }]));
});

test("the connection of the torrents can be changed", async () => {
  answers["GET /web/session"] = () => session({ ...USER, is_admin: true });
  answers["GET /web/settings"] = () => ({
    body: {
      retention: { keep_days: 14, max_storage_gb: null, cleanup_hour: 4 },
      limits: { download_mbps: null, upload_mbps: null, max_connections: 300 },
      connection: { port: null, forwards_port: false, encryption: "allowed", utp: true },
      has_tmdb_key: false,
      has_torbox_key: false,
    },
  });
  answers["PUT /web/settings/connection"] = () => ({});
  open("/szerver");
  const form = (await screen.findByLabelText("Port")).closest("form") as HTMLElement;
  fireEvent.change(within(form).getByLabelText("Port"), { target: { value: "50000" } });
  fireEvent.change(within(form).getByLabelText("Titkosítás"), { target: { value: "required" } });
  fireEvent.click(within(form).getByLabelText(/^uTP/));
  fireEvent.click(within(form).getByRole("button", { name: "Mentés" }));
  await waitFor(() => expect(requests).toHaveLength(1));
  expect(requests[0]?.body).toEqual({
    port: 50000,
    forwards_port: false,
    encryption: "required",
    utp: false,
  });
});

test("the VPN test compares the two addresses", async () => {
  let address = "198.51.100.7";
  answers["GET /web/session"] = () => session({ ...USER, is_admin: true });
  answers["GET /web/vpn"] = () => ({
    body: { is_on: true, connected_since: "2026-01-01T10:00:00Z", problem: null, servers: [] },
  });
  answers["POST /web/vpn/test"] = () => ({
    body: { address, country: "HU", own_address: "203.0.113.9", milliseconds: 42 },
  });
  open("/vpn");
  fireEvent.click(await screen.findByRole("button", { name: "VPN ellenőrzése" }));
  expect((await screen.findByRole("status")).textContent).toContain("Működik");
  expect(screen.getByText("198.51.100.7, HU")).toBeTruthy();
  address = "203.0.113.9";
  click("VPN ellenőrzése");
  expect((await screen.findByRole("alert")).textContent).toContain("nem rejti el");
  expect(screen.queryByRole("status")).toBeNull();
});

test("only the best of each resolution can be kept", async () => {
  answers["GET /web/session"] = () => session(USER);
  answers["GET /web/users/1/preferences"] = () => ({ body: PREFERENCES });
  answers["PUT /web/users/1/preferences"] = (body) => ({ body });
  open("/lista");
  const limit = await screen.findByLabelText(/^Felbontásonként csak a legjobbak/);
  expect(screen.queryByLabelText("Ennyi maradjon felbontásonként")).toBeNull();
  fireEvent.click(limit);
  const count = screen.getByLabelText<HTMLSelectElement>("Ennyi maradjon felbontásonként");
  expect(count.value).toBe("2");
  fireEvent.change(count, { target: { value: "3" } });
  click("Mentés");
  await waitFor(() => expect(requests.at(-1)?.body).toMatchObject({ max_per_resolution: 3 }));
  fireEvent.click(limit);
  click("Mentés");
  await waitFor(() => expect(requests.at(-1)?.body).toMatchObject({ max_per_resolution: null }));
});

test("the age limit of a user is saved at once", async () => {
  const child = { ...USER, id: "2", name: "bela", is_admin: false, used_storage_bytes: 5 * 1024 ** 3 };
  answers["GET /web/session"] = () => session({ ...USER, is_admin: true, used_storage_bytes: 2 * 1024 ** 3 });
  answers["GET /web/users"] = () => ({
    body: [{ ...USER, is_admin: true, used_storage_bytes: 2 * 1024 ** 3 }, child],
  });
  answers["GET /web/trackers"] = () => ({
    body: [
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
    ],
  });
  answers["PUT /web/users/2"] = (body) => ({ body });
  open("/felhasznalok");
  expect(await screen.findByText("Foglalt tárhely: 2 GiB")).toBeTruthy();
  expect(screen.getByText("Foglalt tárhely: 5 GiB")).toBeTruthy();
  const limit = screen.getByLabelText<HTMLSelectElement>("Korhatár");
  expect(limit.value).toBe("");
  fireEvent.change(limit, { target: { value: "12" } });
  await waitFor(() => expect(requests.at(-1)?.body).toMatchObject({ name: "bela", max_age: 12 }));

  const storage = screen.getByLabelText("Tárhelykeret (GiB)");
  fireEvent.change(storage, { target: { value: "50" } });
  fireEvent.submit(storage.closest("form") as HTMLFormElement);
  await waitFor(() => expect(requests.at(-1)?.body).toMatchObject({ name: "bela", max_storage_gb: 50 }));

  fireEvent.click(screen.getByLabelText(/^Minden beállított tracker/));
  await waitFor(() =>
    expect(requests.at(-1)?.body).toMatchObject({ name: "bela", allowed_trackers: ["ncore"] }),
  );
});

test("the cards of the users are closed, and tell when each of them was active", async () => {
  const hourAgo = new Date(Date.now() - 3600_000).toISOString();
  answers["GET /web/session"] = () => session({ ...USER, is_admin: true });
  answers["GET /web/users"] = () => ({
    body: [
      { ...USER, is_admin: true, last_active_at: hourAgo },
      { ...USER, id: "2", name: "bela", last_active_at: null },
    ],
  });
  answers["GET /web/trackers"] = () => ({ body: [] });
  open("/felhasznalok");
  const heading = await screen.findByRole("heading", { name: "bela" });
  const line = heading.closest("summary") as HTMLElement;
  const card = line.closest("details") as HTMLDetailsElement;
  expect(within(line).getByText("Nincs aktivitás")).toBeTruthy();
  expect(screen.getByText("Utoljára aktív: 1 órával ezelőtt")).toBeTruthy();
  expect(card.open).toBe(false);
  fireEvent.click(line);
  expect(card.open).toBe(true);
  expect(within(card).getByLabelText("Korhatár")).toBeTruthy();
  expect(document.querySelectorAll(".folded > details[open]").length).toBe(1);
});

test("a user without trackers can still have TorBox", async () => {
  const bela = { ...USER, id: "2", name: "bela", allowed_trackers: [] };
  answers["GET /web/session"] = () => session({ ...USER, is_admin: true });
  answers["GET /web/users"] = () => ({ body: [bela] });
  answers["GET /web/trackers"] = () => ({ body: [] });
  answers["GET /web/settings"] = () => ({ body: { has_torbox_key: true } });
  answers["PUT /web/users/2"] = (body) => ({ body });
  open("/felhasznalok");
  expect(await screen.findByText(/Most csak azt kapja, ami a TorBoxon megvan/)).toBeTruthy();
  fireEvent.click(screen.getByLabelText(/^Használhatja a TorBoxot/));
  await waitFor(() =>
    expect(requests.at(-1)?.body).toMatchObject({ allowed_trackers: [], uses_cloud: false }),
  );
});

test("the limits and the password of a user are saved one by one", async () => {
  const bela = { ...USER, id: "2", name: "bela", max_streams: 3 as number | null };
  answers["GET /web/session"] = () => session({ ...USER, is_admin: true });
  answers["GET /web/users"] = () => ({ body: [bela] });
  answers["GET /web/trackers"] = () => ({ body: [] });
  answers["PUT /web/users/2"] = (body) => ({ body });
  answers["PUT /web/users/2/password"] = () => ({});
  open("/felhasznalok");

  async function send(label: string, value: string) {
    const field = await screen.findByLabelText(label);
    fireEvent.change(field, { target: { value } });
    const count = requests.length;
    fireEvent.click(within(field.closest("form") as HTMLElement).getByRole("button", { name: "Beállítás" }));
    await waitFor(() => expect(requests.length).toBe(count + 1));
    return requests[count];
  }

  expect(await send("Egyszerre legfeljebb ennyi lejátszás", "")).toEqual({
    what: "PUT /web/users/2",
    body: { ...bela, max_streams: null },
  });
  expect(await send("Tárhelykeret (GiB)", "50")).toEqual({
    what: "PUT /web/users/2",
    body: { ...bela, max_storage_gb: 50 },
  });
  expect(await send("Új jelszó", "hosszú jelszó")).toEqual({
    what: "PUT /web/users/2/password",
    body: { new: "hosszú jelszó" },
  });
});

test("the limits of the traffic and the key of TMDb are saved from their forms", async () => {
  answers["GET /web/session"] = () => session({ ...USER, is_admin: true });
  answers["GET /web/settings"] = () => ({ body: { ...SERVER_SETTINGS, has_tmdb_key: true } });
  answers["PUT /web/settings/limits"] = () => ({});
  answers["PUT /web/settings/tmdb"] = () => ({});
  open("/szerver");
  const upload = await screen.findByLabelText("Feltöltés (Mbit/s)");
  fireEvent.change(upload, { target: { value: "80" } });
  fireEvent.click(within(upload.closest("form") as HTMLElement).getByRole("button", { name: "Mentés" }));
  await waitFor(() => expect(requests.length).toBe(1));
  expect(requests[0]).toEqual({
    what: "PUT /web/settings/limits",
    body: { ...SERVER_SETTINGS.limits, upload_mbps: 80 },
  });
  const card = within(screen.getByRole("heading", { name: "TMDb" }).closest("section") as HTMLElement);
  fireEvent.click(card.getByRole("button", { name: "Kikapcsolás" }));
  fireEvent.click(card.getAllByRole("button", { name: "Kikapcsolás", hidden: true }).at(-1) as HTMLElement);
  await waitFor(() => expect(requests.length).toBe(2));
  expect(requests[1]).toEqual({ what: "PUT /web/settings/tmdb", body: { api_key: null } });
});

test("storage usage is shown on the player page even without a limit", async () => {
  answers["GET /web/session"] = () =>
    session({ ...USER, used_storage_bytes: 12 * 1024 ** 3, max_storage_gb: null });
  open("/");
  expect(await screen.findByText("Foglalt tárhely: 12 GiB")).toBeTruthy();
});

test("manual cleanup can be triggered on demand", async () => {
  let removed: string[] = [];
  answers["GET /web/session"] = () => session({ ...USER, is_admin: true });
  answers["GET /web/settings"] = () => ({ body: SERVER_SETTINGS });
  answers["POST /web/torrents/cleanup"] = () => ({ body: { removed } });
  open("/szerver");
  fireEvent.click(await screen.findByRole("button", { name: "Takarítás most" }));
  expect(await screen.findByText("Nem volt törölhető torrent.")).toBeTruthy();
  removed = ["Film.1", "Film.2"];
  click("Takarítás most");
  expect(await screen.findByText("Törölve: 2 torrent.")).toBeTruthy();
});

test("hundreds of torrents can be looked through", async () => {
  const torrents = Array.from({ length: 120 }, (_, number) => ({
    ...TORRENT,
    info_hash: String(number),
    name: `Film.${String(number).padStart(3, "0")}.1080p`,
    tracker: number % 2 ? "nCore" : "Majomparádé",
    size: (number + 1) * 1024 ** 2,
    is_kept: number === 7,
    upload_rate: number === 5 ? 2048 : 0,
    started_by: number === 9 ? "Bence" : "Anna",
  }));
  answers["GET /web/session"] = () => session({ ...USER, is_admin: true });
  answers["GET /web/torrents"] = () => ({ body: { torrents, free_space: 1 } });
  open("/torrentek");
  const names = () => screen.queryAllByText(/^Film\.\d/).map((row) => row.textContent);
  await screen.findByText("Film.000.1080p");
  expect(names()).toHaveLength(50);
  click("Továbbiak (70)");
  click("Továbbiak (20)");
  expect(names()).toHaveLength(120);
  expect(screen.queryByRole("button", { name: /Továbbiak/ })).toBeNull();

  const choose = (label: string, value: string) =>
    fireEvent.change(screen.getByLabelText(label), { target: { value } });
  choose("Sorrend", "size");
  expect(names()[0]).toBe("Film.119.1080p");
  choose("Keresés", "film 11 ncore");
  expect(names()).toEqual([
    "Film.119.1080p",
    "Film.117.1080p",
    "Film.115.1080p",
    "Film.113.1080p",
    "Film.111.1080p",
    "Film.011.1080p",
  ]);
  expect(screen.getByText("6 találat")).toBeTruthy();
  choose("Keresés", "");
  choose("Sorrend", "speed");
  expect(names()[0]).toBe("Film.005.1080p");
  openTab("Éppen forgalmaz1");
  expect(names()).toEqual(["Film.005.1080p"]);
  openTab("Megtartom1");
  expect(names()).toEqual(["Film.007.1080p"]);
  openTab("Mindegyik120");
  choose("Felhasználó", "Bence");
  expect(names()).toEqual(["Film.009.1080p"]);
  // The numbers follow what is looked for, but no tab disappears because of that.
  const tabs = screen.getAllByRole("tab").map((tab) => tab.textContent);
  expect(tabs).toEqual(["Mindegyik1", "Még nem tudni1", "Megtartom0", "Éppen forgalmaz0"]);
});

test("the log can be searched, and tells the place of an unexpected error", async () => {
  const at = "2026-01-01T10:00:00Z";
  const old = { at, level: "INFO", origin: "hunsource", text: "A HunSource elindult." };
  const crash = {
    at,
    level: "ERROR",
    origin: "uvicorn.error",
    text: "Exception in ASGI application\na.py:5",
  };
  answers["GET /web/session"] = () => session({ ...USER, is_admin: true });
  answers["GET /web/log?only_problems=false&search=&limit=200"] = () => ({ body: [old, crash] });
  answers["GET /web/log?only_problems=false&search=asgi&limit=200"] = () => ({ body: [crash] });
  open("/naplo");
  const [first] = within(await screen.findByRole("list", { name: "Napló" })).getAllByRole("listitem");
  expect(first?.textContent).toContain("Exception in ASGI application");
  expect(screen.getByText("a.py:5").tagName).toBe("PRE");
  fireEvent.change(screen.getByLabelText("Keresés a naplóban"), { target: { value: "asgi " } });
  await waitFor(() => expect(screen.queryByText(/elindult/)).toBeNull());
});

test("the guide and the project can be opened from every page", async () => {
  open("/");
  const guide = await screen.findByRole("link", { name: "Útmutató és tippek" });
  expect(guide.getAttribute("href")).toBe("https://levfero.github.io/HunSource-plugin/");
  const project = screen.getByRole("link", { name: "Tetszik? Dobj csillagot!" });
  expect(project.getAttribute("href")).toBe("https://github.com/Levfero/HunSource-plugin");
});
