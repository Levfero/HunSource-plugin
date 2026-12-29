import { useState } from "react";
import { api } from "../api";
import { FoundCount, matcher, useUserFilter } from "../filters";
import { size } from "../format";
import { locale, t } from "../language";
import { Card, Fact, Field, Loaded, Page, Result, Select, TextField } from "../ui";
import { type Group, groupOf, isActive, speed, type Torrent, TorrentRow } from "./torrent";

const PART = 50; // how many are shown at once

const GROUPS: { value: Group; label: string }[] = [
  { value: "owed", label: t("Még seedelni kell") },
  { value: "unknown", label: t("Még nem tudni") },
  { value: "settled", label: t("Már nem kell seedelni") },
  { value: "kept", label: t("Megtartom") },
];

type Shown = "all" | "active" | Group;
const SHOWN: { value: Shown; label: string; holds: (torrent: Torrent) => boolean }[] = [
  { value: "all", label: t("Mindegyik"), holds: () => true },
  { value: "active", label: t("Éppen forgalmaz"), holds: isActive },
  ...GROUPS.map((group) => ({ ...group, holds: (torrent: Torrent) => groupOf(torrent) === group.value })),
];

type Order = "watched" | "name" | "size" | "uploaded" | "due";
const ORDERS: { value: Order; label: string; compare: (one: Torrent, other: Torrent) => number }[] = [
  { value: "watched", label: t("Utoljára nézett"), compare: () => 0 }, // the server sends them like this
  { value: "name", label: t("Név"), compare: (one, other) => one.name.localeCompare(other.name, locale) },
  { value: "size", label: t("Méret"), compare: (one, other) => other.size - one.size },
  { value: "uploaded", label: t("Feltöltött"), compare: (one, other) => other.uploaded - one.uploaded },
  { value: "due", label: t("Törlés ideje"), compare: (one, other) => dueTime(one) - dueTime(other) },
];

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
            <Card>
              <dl className="numbers">
                <Fact label={t("A lemezen")} value={size(sum(torrents, "size"))} />
                <Fact label={t("Szabad hely")} value={size(free_space)} />
                <Fact label={t("Letöltés")} value={speed(sum(torrents, "download_rate"))} />
                <Fact label={t("Feltöltés")} value={speed(sum(torrents, "upload_rate"))} />
              </dl>
              {torrents.length === 0 ? (
                <p className="hint">{t("Még nincs letöltött torrent.")}</p>
              ) : (
                <>
                  <DiskUse torrents={torrents} free={free_space} />
                  <CleanUpNow />
                </>
              )}
            </Card>
            {torrents.length > 0 && <TorrentList torrents={torrents} />}
          </>
        )}
      </Loaded>
    </Page>
  );
}

/** What the torrents take from the space that they could have, by group. */
function DiskUse({ torrents, free }: { torrents: Torrent[]; free: number }) {
  const all = sum(torrents, "size") + free;
  const parts = GROUPS.map((group) => ({
    ...group,
    size: sum(
      torrents.filter((torrent) => groupOf(torrent) === group.value),
      "size",
    ),
  })).filter((part) => part.size > 0);
  return (
    <div className="disk">
      <div className="disk-bar" aria-hidden="true">
        {parts.map((part) => (
          <span key={part.value} className={part.value} style={{ width: `${(part.size / all) * 100}%` }} />
        ))}
      </div>
      <ul className="facts">
        {parts.map((part) => (
          <li key={part.value}>
            <span className={`dot ${part.value}`} />
            {part.label} <strong>{size(part.size)}</strong>
          </li>
        ))}
      </ul>
    </div>
  );
}

function TorrentList({ torrents }: { torrents: Torrent[] }) {
  const [search, setSearch] = useState("");
  const [shown, setShown] = useState<Shown>("all");
  const [order, setOrder] = useState<Order>("watched");
  const [count, setCount] = useState(PART);

  const user = useUserFilter(torrents.map((torrent) => torrent.started_by));
  const matches = matcher(search);
  const holds = SHOWN.find(({ value }) => value === shown)?.holds ?? isActive;
  const searched = torrents.filter(
    (torrent) =>
      (!user.chosen || torrent.started_by === user.chosen) &&
      matches(`${torrent.name} ${torrent.tracker} ${torrent.started_by ?? ""}`),
  );
  const found = searched.filter(holds).sort(ORDERS.find(({ value }) => value === order)?.compare);

  return (
    <Card>
      <fieldset className="tabs" aria-label={t("Melyek látszanak")}>
        {SHOWN.map(({ value, label, holds }) => (
          <button key={value} type="button" aria-pressed={value === shown} onClick={() => setShown(value)}>
            {value !== "all" && <span className={`dot ${value}`} />}
            {label} <small>{searched.filter(holds).length}</small>
          </button>
        ))}
      </fieldset>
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
      <FoundCount count={found.length} all={torrents.filter(holds).length} />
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

function dueTime({ is_kept, due_at }: Torrent): number {
  return is_kept || !due_at ? Number.MAX_SAFE_INTEGER : Date.parse(due_at);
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
