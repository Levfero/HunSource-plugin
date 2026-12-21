// The server's API. The types come from `openapi.json`, so a change on the server shows up here as a type error.

import { MutationCache, QueryCache, QueryClient } from "@tanstack/react-query";
import createFetchClient from "openapi-fetch";
import createClient from "openapi-react-query";
import type { components, paths } from "./api-types";
import { demoFetch, IS_DEMO } from "./demo";
import { language, t } from "./language";

export type Schemas = components["schemas"];

export class ApiError extends Error {
  status: number;

  constructor(message: string, status: number) {
    super(message);
    this.status = status;
  }
}

// The server only accepts changes with this header, see `adapters/web/access.py`.
const http = createFetchClient<paths>({
  baseUrl: window.location.origin,
  headers: { "X-HunSource": "1", "X-Language": language },
  fetch: (request) => (IS_DEMO ? demoFetch(request) : fetch(request)), // looked up at every call, so that tests can replace it
});
http.use({
  async onResponse({ response }) {
    if (!response.ok) {
      throw new ApiError(await messageOf(response), response.status);
    }
  },
  onError: () => new ApiError(t("A szerver nem érhető el."), 0),
});

async function messageOf(response: Response): Promise<string> {
  if (response.status === 422) {
    return t("Valamelyik érték nem megfelelő.");
  }
  const body = await response.json().catch(() => null);
  return typeof body?.detail === "string" ? body.detail : t("A szerver hibát jelzett.");
}

export const api = createClient(http);

function onError(error: Error) {
  // Somebody may have logged us out: the app shows the login page if the session is really over.
  if (error instanceof ApiError && error.status === 401) {
    queryClient.invalidateQueries({ queryKey: ["get", "/web/session"] });
  }
}

export const queryClient: QueryClient = new QueryClient({
  defaultOptions: { queries: { retry: (count, error) => count < 2 && isTemporary(error) } },
  queryCache: new QueryCache({ onError }),
  // There is little data on a page, so after a change everything is simply asked for again.
  mutationCache: new MutationCache({ onError, onSuccess: () => queryClient.invalidateQueries() }),
});

function isTemporary(error: Error): boolean {
  return error instanceof ApiError && (error.status === 0 || error.status >= 500);
}
