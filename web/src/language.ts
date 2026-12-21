// The language of the pages. Their texts are in the code in Hungarian, the translations are in files of their own.

import { createElement, Fragment, type ReactNode } from "react";
import { ENGLISH } from "./english";

type Hungarian = keyof typeof ENGLISH;
export type Language = "hu" | "en";

/** A new language needs a line here, and a file like `english.ts`. The first one is the default. */
const LANGUAGES: { code: Language; name: string; locale: string; texts?: Record<Hungarian, string> }[] = [
  { code: "hu", name: "Magyar", locale: "hu" },
  { code: "en", name: "English", locale: "en-GB", texts: ENGLISH },
];
export const LANGUAGE_OPTIONS = LANGUAGES.map(({ code, name }) => ({ value: code, label: name }));

const KEY = "language"; // in the memory of the browser
const queryLanguage = new URLSearchParams(window.location.search).get("lang");
// It does not change while the page is open, so the texts can be used outside of the components as well.
const chosen =
  LANGUAGES.find(({ code }) => code === (queryLanguage ?? localStorage.getItem(KEY))) ?? LANGUAGES[0];
export const language: Language = chosen?.code ?? "hu";
export const locale = chosen?.locale;

export function chooseLanguage(code: Language) {
  localStorage.setItem(KEY, code);
  if (new URLSearchParams(window.location.search).has("lang")) {
    const url = new URL(window.location.href);
    url.searchParams.delete("lang");
    window.location.replace(url.toString());
    return;
  }
  window.location.reload();
}

/** The names in a text like `Törlöd ezt a szervert: {name}?`. */
type Names<Text extends string> = Text extends `${string}{${infer Name}}${infer Rest}`
  ? Name | Names<Rest>
  : never;
type Values<Text extends string> = [Names<Text>] extends [never]
  ? []
  : [Record<Names<Text>, string | number>];

/** The text in the chosen language. */
export function t<Text extends Hungarian>(text: Text, ...[values]: Values<Text>): string {
  return parts(text, values ?? {}).join("");
}

/** The same, with links and other elements in the text. */
export function rich<Text extends Hungarian>(text: Text, values: Record<Names<Text>, ReactNode>): ReactNode {
  return parts<ReactNode>(text, values).map((part, index) => createElement(Fragment, { key: index }, part));
}

function parts<Value>(text: Hungarian, values: Record<string, Value>): (Value | string | undefined)[] {
  const translated: string = chosen?.texts?.[text] ?? text;
  return translated.split(/\{(\w+)\}/).map((part, index) => (index % 2 ? values[part] : part));
}
