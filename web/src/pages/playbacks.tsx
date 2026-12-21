import { useState } from "react";
import { api, type Schemas } from "../api";
import { ago } from "../format";
import { locale, t } from "../language";
import { Puli } from "../puli";
import { Card, Field, Loaded, Page, Select } from "../ui";

type Watched = Schemas["WatchedView"];

type Period = "all" | "day" | "week" | "month";
const DAY_MS = 86_400_000;
const PERIODS: { value: Period; label: string; days: number | null }[] = [
  { value: "all", label: t("Mindegyik"), days: null },
  { value: "day", label: t("Utolsó 24 óra"), days: 1 },
  { value: "week", label: t("Utolsó 7 nap"), days: 7 },
  { value: "month", label: t("Utolsó 30 nap"), days: 30 },
];

export function PlaybacksPage() {
  const playbacks = api.useQuery("get", "/web/playbacks", {}, { refetchInterval: 5000 });
  return (
    <Page isWide title={t("Lejátszások")} intro={t("Ki mit néz most, és mit nézett az elmúlt fél évben.")}>
      <Loaded query={playbacks}>
        {({ playing, watched }) => (
          <div className="lounge">
            <Puli mood={playing.length > 0 ? "watching" : "idle"} />
            {playing.length === 0 && (
              <p className="status">
                <strong>{t("Most senki nem néz semmit.")}</strong>
                {t("Indíts el valamit a lejátszóban, és itt követheted, hol tart.")}
              </p>
            )}
            {playing.length > 0 && (
              <Card title={t("Most megy")}>
                <ul className="list">
                  {playing.map((item) => (
                    <li key={`${item.user} ${item.torrent} ${item.file}`}>
                      <div>
                        <strong>{item.file}</strong>
                        <small className="hint">
                          {t("{user}, {when} kezdte", { user: item.user, when: ago(item.started_at) })}
                        </small>
                        <progress max={1} value={item.progress} aria-label={t("Eddig ért a lejátszó")} />
                      </div>
                    </li>
                  ))}
                </ul>
              </Card>
            )}
            <WatchedCard watched={watched} />
          </div>
        )}
      </Loaded>
    </Page>
  );
}

function WatchedCard({ watched }: { watched: Watched[] }) {
  const [search, setSearch] = useState("");
  const [user, setUser] = useState("");
  const [period, setPeriod] = useState<Period>("all");

  const users = [...new Set(watched.map((item) => item.user))].sort((one, other) =>
    one.localeCompare(other, locale),
  );
  const activeUser = users.includes(user) ? user : "";
  const userOptions = [
    { value: "", label: t("Mindegyik") },
    ...users.map((name) => ({ value: name, label: name })),
  ];

  const words = search
    .toLocaleLowerCase(locale)
    .split(/[\s.]+/)
    .filter(Boolean);
  const days = PERIODS.find(({ value }) => value === period)?.days ?? null;
  const oldest = days === null ? null : Date.now() - days * DAY_MS;

  const found = watched.filter((item) => {
    if (activeUser && item.user !== activeUser) {
      return false;
    }
    if (oldest !== null && Date.parse(item.watched_at) < oldest) {
      return false;
    }
    const text = `${item.file} ${item.torrent} ${item.user}`.toLocaleLowerCase(locale);
    return words.every((word) => text.includes(word));
  });

  return (
    <Card title={t("Legutóbb")}>
      {watched.length === 0 ? (
        <p>{t("Még nincs mit mutatni.")}</p>
      ) : (
        <>
          <div className="inputs">
            <Field label={t("Keresés")}>
              {(field) => (
                <input
                  {...field}
                  type="search"
                  placeholder={t("fájl, torrent vagy felhasználó")}
                  value={search}
                  onChange={(event) => setSearch(event.target.value)}
                />
              )}
            </Field>
            <Field label={t("Felhasználó")}>
              {(field) => <Select {...field} options={userOptions} value={activeUser} onChange={setUser} />}
            </Field>
            <Field label={t("Időszak")}>
              {(field) => <Select {...field} options={PERIODS} value={period} onChange={setPeriod} />}
            </Field>
          </div>
          {found.length < watched.length && (
            <p className="hint" role="status">
              {t("{count} találat", { count: found.length })}
            </p>
          )}
          {found.length === 0 ? (
            <p className="hint">{t("Nincs ilyen bejegyzés.")}</p>
          ) : (
            <ul className="list scroll">
              {found.map((item) => (
                <li key={`${item.user} ${item.torrent} ${item.file}`}>
                  <div>
                    {item.file}
                    <small className="hint">
                      {item.user}, {ago(item.watched_at)}
                    </small>
                  </div>
                </li>
              ))}
            </ul>
          )}
        </>
      )}
    </Card>
  );
}
