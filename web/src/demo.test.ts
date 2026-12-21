import { expect, test } from "vitest";
import { demoFetch } from "./demo";

async function call(path: string, init?: RequestInit) {
  const response = await demoFetch(new Request(`http://localhost${path}`, init));
  return { status: response.status, body: await response.json() };
}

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
