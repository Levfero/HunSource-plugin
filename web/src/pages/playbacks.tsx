import { useState } from "react";
import { api, type Schemas } from "../api";
import { FoundCount, matcher, useUserFilter } from "../filters";
import { ago } from "../format";
import { t } from "../language";
import { Puli } from "../puli";
import { Card, Field, Loaded, Page, Select, TextField } from "../ui";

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
    <Page isWide>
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
  const [period, setPeriod] = useState<Period>("all");

  const user = useUserFilter(watched.map((item) => item.user));
  const matches = matcher(search);
  const days = PERIODS.find(({ value }) => value === period)?.days ?? null;
  const oldest = days === null ? null : Date.now() - days * DAY_MS;

  const found = watched.filter((item) => {
    if (user.chosen && item.user !== user.chosen) {
      return false;
    }
    if (oldest !== null && Date.parse(item.watched_at) < oldest) {
      return false;
    }
    return matches(`${item.file} ${item.torrent} ${item.user}`);
  });

  return (
    <Card title={t("Legutóbb")}>
      {watched.length === 0 ? (
        <p>{t("Még nincs mit mutatni.")}</p>
      ) : (
        <>
          <div className="inputs">
            <TextField
              label={t("Keresés")}
              type="search"
              placeholder={t("fájl, torrent vagy felhasználó")}
              value={search}
              onChange={setSearch}
            />
            {user.field}
            <Field label={t("Időszak")}>
              {(field) => <Select {...field} options={PERIODS} value={period} onChange={setPeriod} />}
            </Field>
          </div>
          <FoundCount count={found.length} all={watched.length} />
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
