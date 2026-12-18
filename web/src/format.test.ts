import { expect, test } from "vitest";
import { ago, size } from "./format";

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
