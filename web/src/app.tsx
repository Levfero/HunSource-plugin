import { type ComponentType, useEffect } from "react";
import { api, type Schemas } from "./api";
import { IS_DEMO } from "./demo";
import { Icon, type IconName } from "./icons";
import { language, t } from "./language";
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
import { Elsewhere, LanguageChoice, Loaded } from "./ui";

export type User = Schemas["UserView"];
export type PageProps = { user: User };

type PageEntry = {
  path: string;
  title: string;
  icon: IconName;
  view: ComponentType<PageProps>;
  admin?: boolean;
};

/** A new page only needs a new line here. */
const GROUPS: { title: string; pages: PageEntry[] }[] = [
  {
    title: t("Alap"),
    pages: [
      { path: "/", title: t("Lejátszó"), icon: "play", view: PlayerPage },
      { path: "/lista", title: t("Streamlista"), icon: "list", view: PreferencesPage },
      { path: "/eszkoz", title: t("Eszköz párosítása"), icon: "devices", view: DevicePage },
      { path: "/fiok", title: t("Fiókom"), icon: "user", view: AccountPage },
    ],
  },
  {
    title: t("Média"),
    pages: [
      { path: "/lejatszasok", title: t("Lejátszások"), icon: "history", admin: true, view: PlaybacksPage },
      { path: "/trackerek", title: t("Trackerek"), icon: "search", admin: true, view: TrackersPage },
      { path: "/torrentek", title: t("Torrentek"), icon: "download", admin: true, view: TorrentsPage },
    ],
  },
  {
    title: t("Rendszer"),
    pages: [
      { path: "/felhasznalok", title: t("Felhasználók"), icon: "users", admin: true, view: UsersPage },
      { path: "/vpn", title: "VPN", icon: "shield", admin: true, view: VpnPage },
      { path: "/szerver", title: t("Szerver"), icon: "server", admin: true, view: ServerPage },
      { path: "/naplo", title: t("Napló"), icon: "log", admin: true, view: LogPage },
    ],
  },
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

const GUIDE = "https://levfero.github.io/HunSource-plugin/";

function guideHref(): string {
  if (IS_DEMO) {
    return language === "en" ? "../en/" : "../";
  }
  return language === "en" ? `${GUIDE}en/` : GUIDE;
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
  const groups = GROUPS.map(({ title, pages }) => ({
    title,
    pages: pages.filter((page) => user.is_admin || !page.admin),
  })).filter(({ pages }) => pages.length > 0);
  const pages = groups.flatMap((group) => group.pages);
  const current = pages.find((page) => page.path === path) ?? pages[0];
  if (!current) {
    return null;
  }
  return (
    <div className={IS_DEMO ? "demo-shell" : undefined}>
      {IS_DEMO && (
        <div className="demo-banner" role="status">
          <span>{t("Bemutató felület — mintaadatokkal. Semmi nem mentődik el.")}</span>
          <a className="demo-back" href={guideHref()}>
            {t("Vissza az útmutatóhoz")}
          </a>
        </div>
      )}
      <div className="layout">
        <header>
          <a href="#/" className="brand">
            <img src={`${import.meta.env.BASE_URL}icon.svg`} alt="" width="34" height="34" />
            <img src={`${import.meta.env.BASE_URL}wordmark.svg`} alt="HunSource" height="22" />
          </a>
          <nav aria-label={t("Oldalak")}>
            {groups.map((group) => (
              <section key={group.title} aria-label={group.title}>
                {groups.length > 1 && <h2>{group.title}</h2>}
                {group.pages.map((page) => (
                  <a
                    key={page.path}
                    href={`#${page.path}`}
                    aria-current={page === current ? "page" : undefined}
                  >
                    <Icon name={page.icon} />
                    {page.title}
                  </a>
                ))}
              </section>
            ))}
          </nav>
          <div className="links">
            {IS_DEMO ? (
              <a href={guideHref()}>
                <Icon name="book" size={16} />
                {t("Útmutató és tippek")}
              </a>
            ) : (
              <Elsewhere href={guideHref()}>
                <Icon name="book" size={16} />
                {t("Útmutató és tippek")}
              </Elsewhere>
            )}
            <Elsewhere href="https://github.com/Levfero/HunSource-plugin">
              <Icon name="star" size={16} />
              {t("Tetszik? Dobj csillagot!")}
            </Elsewhere>
          </div>
          <div className="who">
            <strong>{user.name}</strong>
            {!IS_DEMO && (
              <button
                type="button"
                className="small"
                disabled={logOut.isPending}
                onClick={() => logOut.mutate({})}
              >
                {t("Kilépés")}
              </button>
            )}
            <LanguageChoice />
            <small className="hint">{version}</small>
          </div>
        </header>
        <current.view user={user} />
      </div>
    </div>
  );
}
