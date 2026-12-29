import { expect, test } from "vitest";
import { trackerColour } from "./trackers";

test("a tracker always has the same colour, and an unknown one has none", () => {
  expect(trackerColour("nCore").color).toMatch(/^#[0-9a-f]{6}$/);
  expect(trackerColour("nCore")).toEqual(trackerColour("nCore"));
  expect(trackerColour("nCore")).not.toEqual(trackerColour("HunTorrent"));
  expect(trackerColour("Ismeretlen")).toEqual({});
});
