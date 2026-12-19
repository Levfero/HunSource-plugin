// The interface after somebody has chosen English.

import { QueryClientProvider } from "@tanstack/react-query";
import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vitest";

// Before the imports, because the language is read when the page is opened.
vi.hoisted(() => localStorage.setItem("language", "en"));

import { queryClient } from "./api";
import { App } from "./app";
import { ago, size } from "./format";

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

test("the login page is in English, and the server is told to answer in English", async () => {
  const languages: (string | null)[] = [];
  vi.stubGlobal("fetch", async (request: Request) => {
    languages.push(request.headers.get("X-Language"));
    return request.method === "GET"
      ? Response.json({ user: null, needs_setup: false, version: "1.2.3" })
      : Response.json({ detail: "Wrong user name or password." }, { status: 401 });
  });
  render(
    <QueryClientProvider client={queryClient}>
      <App />
    </QueryClientProvider>,
  );
  fireEvent.change(await screen.findByLabelText("User name"), { target: { value: "anna" } });
  fireEvent.change(screen.getByLabelText("Password"), { target: { value: "wrong" } });
  fireEvent.click(screen.getByRole("button", { name: "Log in" }));
  expect((await screen.findByRole("alert")).textContent).toBe("Wrong user name or password.");
  expect(new Set(languages)).toEqual(new Set(["en"]));
});

test("numbers and times are written in the English way", () => {
  expect(size(1.5 * 1024 ** 3)).toBe("1.5 GiB");
  expect(ago("2026-01-10T11:50:00Z", Date.parse("2026-01-10T12:00:30Z"))).toBe("10 minutes ago");
});
