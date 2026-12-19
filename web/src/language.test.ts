import { expect, test } from "vitest";
import { ENGLISH } from "./english";

const SOURCES = import.meta.glob<string>(
  ["./**/*.{ts,tsx}", "!./**/*.test.*", "!./english.ts", "!./api-types.ts"],
  {
    query: "?raw",
    import: "default",
    eager: true,
  },
);
const CALL = /\b(?:t|rich)\(\s*"([^"]+)"/g;

test("every text is translated, and nothing is translated in vain", () => {
  const used = new Set<string>();
  for (const [file, source] of Object.entries(SOURCES)) {
    for (const [, text] of source.matchAll(CALL)) {
      used.add(text as string);
    }
    // A text that was not given to `t` would stay Hungarian without anybody noticing.
    const rest = source.replace(CALL, "").replace(/^\s*(\/\/|\/\*|\*).*$/gm, "");
    expect(rest.match(/.*[áéíóöőúüű].*/gi) ?? [], file).toEqual([]);
  }
  expect(Object.keys(ENGLISH).filter((text) => !used.has(text))).toEqual([]);
});

test.each(Object.entries(ENGLISH))("%s", (hungarian, english) => {
  const names = (text: string) => [...text.matchAll(/\{\w+\}/g)].map(String).sort();
  expect(names(english)).toEqual(names(hungarian));
});
