import { type ComponentType, useEffect } from "react";
import { api, type Schemas } from "./api";
import { AccountPage } from "./pages/account";
import { DevicePage } from "./pages/device";
import { LogPage } from "./pages/log";
import { LoginPage } from "./pages/login";
import { PlaybacksPage } from "./pages/playbacks";
import { PlayerPage } from "./pages/player";
import { PreferencesPage } from "./pages/preferences";
import { ServerPage } from "./pages/server";
import { TorrentsPage } from "./pages/torrents";
import { TrackersPage } from "./pages/trackers";
import { UsersPage } from "./pages/users";
import { VpnPage } from "./pages/vpn";
import { usePath } from "./router";
import { Loaded } from "./ui";

export type User = Schemas["UserView"];
export type PageProps = { user: User };

/** A new page only needs a new line here. */
const PAGES: { path: string; title: string; admin?: boolean; view: ComponentType<PageProps> }[] = [
  { path: "/", title: "Lejátszó", view: PlayerPage },
  { path: "/lista", title: "Streamlista", view: PreferencesPage },
  { path: "/eszkoz", title: "Eszköz párosítása", view: DevicePage },
  { path: "/fiok", title: "Fiókom", view: AccountPage },
  { path: "/lejatszasok", title: "Lejátszások", admin: true, view: PlaybacksPage },
  { path: "/trackerek", title: "Trackerek", admin: true, view: TrackersPage },
  { path: "/torrentek", title: "Torrentek", admin: true, view: TorrentsPage },
  { path: "/felhasznalok", title: "Felhasználók", admin: true, view: UsersPage },
  { path: "/vpn", title: "VPN", admin: true, view: VpnPage },
  { path: "/szerver", title: "Szerver", admin: true, view: ServerPage },
  { path: "/naplo", title: "Napló", admin: true, view: LogPage },
];

export function App() {
  const session = api.useQuery("get", "/web/session");
  return (
    <Loaded query={session}>
      {({ user, needs_setup, version }) =>
        user ? <Layout user={user} version={version} /> : <LoginPage isSetup={needs_setup} />
      }
    </Loaded>
  );
}

function Layout({ user, version }: { user: User; version: string }) {
  const path = usePath();
  // biome-ignore lint/correctness/useExhaustiveDependencies: a new page starts at its top
  useEffect(() => {
    window.scrollTo(0, 0); // newer browsers return a promise, which React must not get
  }, [path]);
  const logOut = api.useMutation("delete", "/web/session", {
    // A fresh start, so that nothing of this user stays in the memory of the page.
    onSuccess: () => window.location.replace("/"),
  });
  const pages = PAGES.filter((page) => user.is_admin || !page.admin);
  const current = pages.find((page) => page.path === path) ?? pages[0];
  if (!current) {
    return null;
  }
  return (
    <div className="layout">
      <header>
        <a href="#/" className="brand">
          <img src="/icon.svg" alt="" width="34" height="34" />
          <img src="/wordmark.svg" alt="HunSource" height="22" />
        </a>
        <nav aria-label="Oldalak">
          {pages.map((page) => (
            <a key={page.path} href={`#${page.path}`} aria-current={page === current ? "page" : undefined}>
              {page.title}
            </a>
          ))}
        </nav>
        <div className="who">
          <span>{user.name}</span>
          <button
            type="button"
            className="small"
            disabled={logOut.isPending}
            onClick={() => logOut.mutate({})}
          >
            Kilépés
          </button>
          <small className="hint">{version}</small>
        </div>
      </header>
      <current.view user={user} />
    </div>
  );
}
