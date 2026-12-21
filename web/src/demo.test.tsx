import { QueryClientProvider } from "@tanstack/react-query";
import { cleanup, render, screen } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vitest";
import { queryClient } from "./api";
import { App } from "./app";
import { demoFetch } from "./demo";

async function call(path: string, init?: RequestInit) {
  const response = await demoFetch(new Request(`http://localhost${path}`, init));
  return { status: response.status, body: await response.json() };
}

afterEach(() => {
  cleanup();
  queryClient.clear();
  vi.unstubAllGlobals();
  window.location.hash = "";
});

test("serves sample data for every read-only admin endpoint", async () => {
  for (const path of [
    "/web/session",
    "/web/users",
    "/web/users/1/preferences",
    "/web/tracker-names",
    "/web/cards",
    "/web/trackers",
    "/web/torrents",
    "/web/torrents/b2c3d4e5f60718293a4b5c6d7e8f901234567890",
    "/web/playbacks",
    "/web/vpn",
    "/web/settings",
    "/web/https",
    "/web/backups",
    "/web/log",
  ]) {
    const { status } = await call(path);
    expect(status, path).toBe(200);
  }
});

test("filters demo log entries and previews card templates", async () => {
  const problems = await call("/web/log?only_problems=true");
  expect(problems.status).toBe(200);
  expect(problems.body.every((line: { level: string }) => line.level !== "INFO")).toBe(true);

  const preview = await call("/web/cards/preview", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      card: { name: "{stream.resolution}", description: "{addon.name} {stream.size::sbytes2}" },
      text_language: "en",
      languages: ["hun"],
    }),
  });
  expect(preview.status).toBe(200);
  expect(preview.body.examples[0].name).toBe("2160p");
  expect(preview.body.examples[0].description).toContain("24.6 GiB");
});

test("renders all four demo card presets cleanly in Hungarian and English", async () => {
  const { body: cards } = await call("/web/cards");
  expect(cards.presets.map((preset: { id: string }) => preset.id)).toEqual([
    "default",
    "short",
    "classic",
    "cinema",
  ]);
  for (const preset of cards.presets) {
    for (const text_language of ["hu", "en"]) {
      const { status, body } = await call("/web/cards/preview", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ card: preset.card, text_language, languages: ["hun"] }),
      });
      expect(status).toBe(200);
      expect(body.unknown, `${preset.id}/${text_language}`).toEqual([]);
      expect(body.examples).toHaveLength(4);
      for (const example of body.examples) {
        expect(example.name).not.toContain("{");
        expect(example.description).not.toContain("{");
      }
    }
  }
  const { body: standard } = await call("/web/cards/preview", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ card: cards.presets[0].card, text_language: "hu", languages: ["hun"] }),
  });
  expect(standard.examples[0].name).toContain("🟣 4K · DV · ⚡ Letöltve");
  expect(standard.examples[0].description).toContain("WEB-DL · HEVC · Netflix · Extended");
  expect(standard.examples[1].name).toContain("🕒 Legutóbb használt");
  expect(standard.examples[1].name).toContain("🔵 Full HD · ⬇️ 42%");
  expect(standard.examples[1].description).toContain("BluRay · AVC");
});

test("allows VPN test probe and blocks mutating requests cleanly", async () => {
  const probe = await call("/web/vpn/test", { method: "POST" });
  expect(probe.status).toBe(200);
  expect(probe.body.country).toBe("DE");

  const blocked = await call("/web/settings/retention", {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ keep_days: 7, max_storage_gb: null, cleanup_hour: 4 }),
  });
  expect(blocked.status).toBe(403);
  expect(typeof blocked.body.detail).toBe("string");
});

test("renders every admin page in front of demoFetch without errors", async () => {
  vi.stubGlobal("scrollTo", vi.fn());
  vi.stubGlobal("fetch", (request: Request) => demoFetch(request));
  const pages: [string, string, number][] = [
    ["/", "Lejátszó", 1],
    ["/lista", "Streamlista", 1],
    ["/eszkoz", "Eszköz párosítása", 1],
    ["/fiok", "Fiókom", 1],
    ["/lejatszasok", "Legutóbb", 2],
    ["/trackerek", "Trackerek", 1],
    ["/torrentek", "Torrentek", 1],
    ["/felhasznalok", "Felhasználók", 1],
    ["/vpn", "VPN", 1],
    ["/szerver", "Szerver", 1],
    ["/naplo", "Napló", 1],
  ];
  for (const [route, heading, level] of pages) {
    cleanup();
    queryClient.clear();
    window.location.hash = `#${route}`;
    render(
      <QueryClientProvider client={queryClient}>
        <App />
      </QueryClientProvider>,
    );
    expect(await screen.findByRole("heading", { level, name: heading })).toBeTruthy();
    expect(screen.queryByRole("alert")).toBeNull();
  }
});
