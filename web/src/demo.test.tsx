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
      card: { name: "{stream.resolution}", description: "{addon.name} {stream.size}" },
      text_language: "en",
      languages: ["hun"],
    }),
  });
  expect(preview.status).toBe(200);
  expect(preview.body.examples[0].name).toBe("2160p");
  expect(preview.body.examples[0].description).toContain("24.6 GiB");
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
  const pages: [string, string][] = [
    ["/", "Lejátszó"],
    ["/lista", "Streamlista"],
    ["/eszkoz", "Eszköz párosítása"],
    ["/fiok", "Fiókom"],
    ["/lejatszasok", "Lejátszások"],
    ["/trackerek", "Trackerek"],
    ["/torrentek", "Torrentek"],
    ["/felhasznalok", "Felhasználók"],
    ["/vpn", "VPN"],
    ["/szerver", "Szerver"],
    ["/naplo", "Napló"],
  ];
  for (const [route, heading] of pages) {
    cleanup();
    queryClient.clear();
    window.location.hash = `#${route}`;
    render(
      <QueryClientProvider client={queryClient}>
        <App />
      </QueryClientProvider>,
    );
    expect(await screen.findByRole("heading", { level: 1, name: heading })).toBeTruthy();
    expect(screen.queryByRole("alert")).toBeNull();
  }
});
