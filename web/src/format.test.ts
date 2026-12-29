import { expect, test } from "vitest";
import { ago, duration, moment, percent, size, until } from "./format";

test.each([
  [0, "0 KiB"],
  [10 * 1024, "10 KiB"],
  [1.5 * 1024 ** 3, "1,5 GiB"],
  [2 * 1024 ** 4, "2 TiB"],
])("size of %d bytes", (bytes, expected) => {
  expect(size(bytes)).toBe(expected);
});

test.each([
  ["2026-01-10T12:00:00Z", "az imént"],
  ["2026-01-10T11:50:00Z", "10 perccel ezelőtt"],
  ["2026-01-10T09:30:00Z", "2 órával ezelőtt"],
  ["2026-01-09T11:00:00Z", "tegnap"],
])("time since %s", (time, expected) => {
  expect(ago(time, Date.parse("2026-01-10T12:00:30Z"))).toBe(expected);
});

test.each([
  ["2026-01-24T11:00:00Z", "14 nap múlva"],
  ["2026-01-11T15:00:00Z", "27 óra múlva"],
  ["2026-01-10T12:01:00Z", "1 perc múlva"],
  ["2026-01-09T12:00:00Z", "1 perc múlva"],
])("time until %s", (time, expected) => {
  expect(until(time, Date.parse("2026-01-10T12:00:30Z"))).toBe(expected);
});

test.each([
  [2 * 24 * 3600 + 3 * 3600 + 59, "2 nap 3 óra"],
  [24 * 3600 + 300, "1 nap 5 perc"],
  [5, "1 perc"],
])("a duration of %d seconds", (seconds, expected) => {
  expect(duration(seconds)).toBe(expected);
});

test.each([
  [999, 1000, "99%"],
  [1000, 1000, "100%"],
  [0, 0, "100%"],
])("%d of %d", (done, size, expected) => {
  expect(percent(done, size)).toBe(expected);
});

test("a moment only has a year if it is far away", () => {
  const now = new Date(2026, 11, 29).getTime();
  expect(moment(new Date(2026, 11, 31, 13, 15).toISOString(), now)).toBe("dec. 31. 13:15");
  expect(moment(new Date(2027, 0, 12, 11, 42).toISOString(), now)).toBe("jan. 12. 11:42");
  expect(moment(new Date(2028, 0, 12, 11, 42).toISOString(), now)).toBe("2028. jan. 12. 11:42");
});
