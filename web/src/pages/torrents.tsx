import { useEffect, useState } from "react";
import { api } from "../api";
import { PartsBar, Spark } from "../charts";
import { FoundCount, matcher, useUserFilter } from "../filters";
import { clock, size } from "../format";
import { locale, t } from "../language";
import { Card, Fact, Field, Loaded, Page, Result, Select, Tabs, TextField } from "../ui";
import { ALL_FATES, FATES, type Fate, fateOf, rate, speed, type Torrent, TorrentRow } from "./torrent";

const PART = 50; // how many are shown at once

type Shown = Fate | "all" | "active";

type Order = "watched" | "name" | "size" | "speed" | "uploaded" | "due";
const ORDERS: { value: Order; label: string; compare: (one: Torrent, other: Torrent) => number }[] = [
  { value: "watched", label: t("Utoljára nézett"), compare: () => 0 }, // the server sends them like this
  { value: "name", label: t("Név"), compare: (one, other) => one.name.localeCompare(other.name, locale) },
  { value: "size", label: t("Méret"), compare: (one, other) => other.size - one.size },
  { value: "speed", label: t("Forgalom"), compare: (one, other) => rate(other) - rate(one) },
  { value: "uploaded", label: t("Feltöltött"), compare: (one, other) => other.uploaded - one.uploaded },
  { value: "due", label: t("Törlés ideje"), compare: (one, other) => dueTime(one) - dueTime(other) },
];

const MOMENTS = 60; // of the traffic, one for each answer of the server

export function TorrentsPage() {
  const storage = api.useQuery("get", "/web/torrents", {}, { refetchInterval: 3000 });
  return (
    <Page
      isWide
      title={t("Torrentek")}
      intro={t(
        "Amit megnéztetek, az itt marad és seedel. A szerver magától csak azt törli, amit a tracker szerint már nem kell seedelni.",
      )}
    >
      <Loaded query={storage}>
        {({ torrents, free_space, problem }) => (
          <>
            {problem && <Result error={new Error(problem)} />}
            <div className="columns overview">
              <Storage torrents={torrents} free={free_space} />
              <Traffic torrents={torrents} at={storage.dataUpdatedAt} />
            </div>
            {torrents.length === 0 ? (
              <p className="hint">{t("Még nincs letöltött torrent.")}</p>
            ) : (
              <TorrentList torrents={torrents} />
            )}
          </>
        )}
      </Loaded>
    </Page>
  );
}

/** What takes the space, by what will become of it. */
function Storage({ torrents, free }: { torrents: Torrent[]; free: number }) {
  const parts = ALL_FATES.map((fate) => ({
    kind: fate as string,
    label: FATES[fate],
    amount: sum(
      torrents.filter((torrent) => fateOf(torrent) === fate),
      "size",
    ),
  })).filter(({ amount }) => amount > 0);
  const all = [...parts, { kind: "free", label: t("Szabad hely"), amount: free }];
  return (
    <Card title={t("A lemezen")} aside={torrents.length > 0 && <CleanUpNow />}>
      <p className="headline">
        <strong>{size(sum(torrents, "size"))}</strong> {t("{count} torrent", { count: torrents.length })}
      </p>
      <PartsBar parts={all.map((part) => ({ ...part, tip: `${part.label}: ${size(part.amount)}` }))} />
      <ul className="legend">
        {all.map(({ kind, label, amount }) => (
          <li key={kind}>
            <span className={`key ${kind}`} />
            {label}
            <strong>{size(amount)}</strong>
          </li>
        ))}
      </ul>
    </Card>
  );
}

type Moment = { at: number; download: number; upload: number };

/** The speeds of the last few minutes, since the page was opened. `at`: when the server has told these. */
function Traffic({ torrents, at }: { torrents: Torrent[]; at: number }) {
  const [moments, setMoments] = useState<Moment[]>([]);
  const [pointed, setPointed] = useState<number | null>(null);
  const download = sum(torrents, "download_rate");
  const upload = sum(torrents, "upload_rate");
  useEffect(() => {
    setMoments((before) => [...before.slice(1 - MOMENTS), { at, download, upload }]);
  }, [at, download, upload]);
  const chosen = pointed === null ? undefined : moments[pointed];
  const told = chosen ?? { download, upload };
  return (
    <Card
      title={t("Forgalom")}
      aside={chosen && <span className="hint">{clock(new Date(chosen.at).toISOString())}</span>}
    >
      <dl className="numbers">
        <Fact label={t("Letöltés")} value={<span className="down">↓ {speed(told.download)}</span>} />
        <Fact label={t("Feltöltés")} value={<span className="up">↑ {speed(told.upload)}</span>} />
      </dl>
      <Spark
        lines={[
          { kind: "down", values: moments.map((moment) => moment.download), isFilled: true },
          { kind: "up", values: moments.map((moment) => moment.upload) },
        ]}
        room={MOMENTS}
        pointed={pointed}
        onPoint={setPointed}
      />
    </Card>
  );
}

function TorrentList({ torrents }: { torrents: Torrent[] }) {
  const [search, setSearch] = useState("");
  const [shown, setShown] = useState<Shown>("all");
  const [order, setOrder] = useState<Order>("watched");
  const [count, setCount] = useState(PART);

  const user = useUserFilter(torrents.map((torrent) => torrent.started_by));
  const matches = matcher(search);
  const wanted = torrents.filter(
    ({ name, tracker, started_by }) =>
      (!user.chosen || started_by === user.chosen) && matches(`${name} ${tracker ?? ""} ${started_by ?? ""}`),
  );
  const found = wanted
    .filter((torrent) => isShown(torrent, shown))
    .sort(ORDERS.find(({ value }) => value === order)?.compare);

  // An empty tab is only there while it is the chosen one. The search does not take any away, or they would jump.
  const tabs = [
    { value: "all" as Shown, label: t("Mindegyik") },
    ...ALL_FATES.map((fate) => ({ value: fate as Shown, kind: fate, label: FATES[fate] })),
    { value: "active" as Shown, kind: "live", label: t("Éppen forgalmaz") },
  ]
    .filter(({ value }) => value === shown || torrents.some((torrent) => isShown(torrent, value)))
    .map((tab) => ({ ...tab, count: wanted.filter((torrent) => isShown(torrent, tab.value)).length }));
  return (
    <Card>
      <Tabs label={t("Melyek látszanak")} tabs={tabs} value={shown} onChange={setShown} />
      <div className="inputs">
        <TextField
          label={t("Keresés")}
          type="search"
          placeholder={t("név, tracker vagy felhasználó")}
          value={search}
          onChange={setSearch}
        />
        {user.field}
        <Field label={t("Sorrend")}>
          {(field) => <Select {...field} options={ORDERS} value={order} onChange={setOrder} />}
        </Field>
      </div>
      <FoundCount count={found.length} all={torrents.length} />
      <ul className="torrents">
        {found.slice(0, count).map((torrent) => (
          <TorrentRow key={torrent.info_hash} torrent={torrent} />
        ))}
      </ul>
      {found.length > count && (
        <button type="button" onClick={() => setCount(count + PART)}>
          {t("Továbbiak ({count})", { count: found.length - count })}
        </button>
      )}
    </Card>
  );
}

function isShown(torrent: Torrent, shown: Shown): boolean {
  if (shown === "active") {
    return torrent.in_use || rate(torrent) > 0;
  }
  return shown === "all" || fateOf(torrent) === shown;
}

/** What still has to be seeded stays until the end of that. What is not deleted by its age comes last. */
function dueTime({ is_kept, due_at, owed_until }: Torrent): number {
  return is_kept || !due_at
    ? Number.MAX_SAFE_INTEGER
    : Math.max(Date.parse(due_at), Date.parse(owed_until ?? due_at));
}

function sum(torrents: Torrent[], key: "size" | "download_rate" | "upload_rate"): number {
  return torrents.reduce((total, torrent) => total + torrent[key], 0);
}

export function CleanUpNow() {
  const clean = api.useMutation("post", "/web/torrents/cleanup");
  const removed = clean.data?.removed;
  const done =
    removed &&
    (removed.length === 0
      ? t("Nem volt törölhető torrent.")
      : t("Törölve: {count} torrent.", { count: removed.length }));
  return (
    <div className="row wrap">
      <button type="button" disabled={clean.isPending} onClick={() => clean.mutate({})}>
        {clean.isPending ? t("Takarítás…") : t("Takarítás most")}
      </button>
      <Result error={clean.error} done={done} />
    </div>
  );
}
