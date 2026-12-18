import { useSyncExternalStore } from "react";

function subscribe(changed: () => void) {
  window.addEventListener("hashchange", changed);
  return () => window.removeEventListener("hashchange", changed);
}

/** The page is after the `#`, so the server does not have to know the pages. */
export function usePath(): string {
  return useSyncExternalStore(subscribe, () => window.location.hash.slice(1) || "/");
}
