import { useEffect, useRef, useState } from "react";
import { ApiError, api, type Schemas } from "../api";
import { ago, duration, percent, size, until } from "../format";
import { locale, t } from "../language";
import { Card, Check, ConfirmButton, Elsewhere, Fact, Field, Loaded, Page, Result, Select } from "../ui";

type Torrent = Schemas["TorrentView"];

const PART = 50; // how many are shown at once

type Shown = "all" | "active" | "owed" | "due" | "kept";
const SHOWN: { value: Shown; label: string; holds: (torrent: Torrent) => boolean }[] = [
  { value: "all", label: t("Mindegyik"), holds: () => true },
  { value: "active", label: t("Éppen forgalmaz"), holds: isActive },
  { value: "owed", label: t("Még seedelni kell"), holds: ({ is_owed }) => is_owed === true },
  { value: "due", label: t("Magától törlődik"), holds: ({ is_kept, due_at }) => !is_kept && due_at !== null },
  { value: "kept", label: t("Megtartom"), holds: ({ is_kept }) => is_kept },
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
            <dl className="numbers">
              <Fact label={t("Torrentek száma")} value={torrents.length} />
              <Fact label={t("A lemezen")} value={size(sum(torrents, "size"))} />
              <Fact label={t("Szabad hely")} value={size(free_space)} />
              <Fact label={t("Letöltés")} value={speed(sum(torrents, "download_rate"))} />
              <Fact label={t("Feltöltés")} value={speed(sum(torrents, "upload_rate"))} />
            </dl>
            {torrents.length === 0 ? (
              <p className="hint">{t("Még nincs letöltött torrent.")}</p>
            ) : (
              <>
                <CleanUpNow />
                <TorrentList torrents={torrents} />
              </>
            )}
          </>
        )}
      </Loaded>
    </Page>
  );
}

function TorrentList({ torrents }: { torrents: Torrent[] }) {
  const [search, setSearch] = useState("");
  const [shown, setShown] = useState<Shown>("all");
  const [user, setUser] = useState("");
  const [order, setOrder] = useState<Order>("watched");
  const [count, setCount] = useState(PART);

  const users = [
    ...new Set(torrents.map((torrent) => torrent.started_by).filter((name): name is string => Boolean(name))),
  ].sort((one, other) => one.localeCompare(other, locale));
  const activeUser = users.includes(user) ? user : "";
  const userOptions = [
    { value: "", label: t("Mindegyik") },
    ...users.map((name) => ({ value: name, label: name })),
  ];

  const words = search.toLocaleLowerCase(locale).split(/[\s.]+/);
  const holds = SHOWN.find(({ value }) => value === shown)?.holds ?? isActive;
  const found = torrents
    .filter((torrent) => {
      if (activeUser && torrent.started_by !== activeUser) {
        return false;
      }
      const name = `${torrent.name} ${torrent.tracker} ${torrent.started_by ?? ""}`.toLocaleLowerCase(locale);
      return holds(torrent) && words.every((word) => name.includes(word));
    })
    .sort(ORDERS.find(({ value }) => value === order)?.compare);

  return (
    <Card>
      <div className="inputs">
        <Field label={t("Keresés")}>
          {(field) => (
            <input
              {...field}
              type="search"
              placeholder={t("név, tracker vagy felhasználó")}
              value={search}
              onChange={(event) => setSearch(event.target.value)}
            />
          )}
        </Field>
        <Field label={t("Melyek látszanak")}>
          {(field) => <Select {...field} options={SHOWN} value={shown} onChange={setShown} />}
        </Field>
        {users.length > 0 && (
          <Field label={t("Felhasználó")}>
            {(field) => <Select {...field} options={userOptions} value={activeUser} onChange={setUser} />}
          </Field>
        )}
        <Field label={t("Sorrend")}>
          {(field) => <Select {...field} options={ORDERS} value={order} onChange={setOrder} />}
        </Field>
      </div>
      {found.length < torrents.length && (
        <p className="hint" role="status">
          {t("{count} találat", { count: found.length })}
        </p>
      )}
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

function isActive({ in_use, download_rate, upload_rate }: Torrent): boolean {
  return in_use || download_rate + upload_rate > 0;
}

function dueTime({ is_kept, due_at }: Torrent): number {
  return is_kept || !due_at ? Number.MAX_SAFE_INTEGER : Date.parse(due_at);
}

function speed(rate: number): string {
  return `${size(rate)}/s`;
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

function TorrentRow({ torrent }: { torrent: Torrent }) {
  const [isOpen, setOpen] = useState(false);
  const isComplete = torrent.size >= torrent.full_size;
  return (
    <li>
      <details
        onToggle={(event) => event.target === event.currentTarget && setOpen(event.currentTarget.open)}
      >
        <summary>
          <strong>{torrent.name}</strong>
          <span className="facts">
            <span>
              {isComplete ? size(torrent.size) : `${size(torrent.size)} / ${size(torrent.full_size)}`} (
              {percent(torrent.size, torrent.full_size)})
            </span>
            <span>{t("feltöltve {size}", { size: size(torrent.uploaded) })}</span>
            {torrent.tracker && <span>{torrent.tracker}</span>}
            {torrent.started_by && <span>{torrent.started_by}</span>}
            <span>
              {torrent.in_use
                ? t("most nézik")
                : torrent.watched_at && t("nézve {when}", { when: ago(torrent.watched_at) })}
            </span>
            {torrent.download_rate > 0 && <span className="moving">↓ {speed(torrent.download_rate)}</span>}
            {torrent.upload_rate > 0 && <span className="moving">↑ {speed(torrent.upload_rate)}</span>}
          </span>
          <small className="hint">
            {seeding(torrent)} {deletion(torrent)}
          </small>
        </summary>
        {isOpen && <OpenTorrent torrent={torrent} />}
      </details>
    </li>
  );
}

function OpenTorrent({ torrent }: { torrent: Torrent }) {
  const keep = api.useMutation("put", "/web/torrents/{info_hash}/kept");
  const whole = api.useMutation("put", "/web/torrents/{info_hash}/whole");
  const params = { path: { info_hash: torrent.info_hash } };
  return (
    <div className="stack">
      <Check
        label={t("Megtartom")}
        hint={t("Kivétel az automatikus törlés alól.")}
        checked={torrent.is_kept}
        onChange={(is_kept) => keep.mutate({ params, body: { is_kept } })}
      />
      <Check
        label={t("Teljes letöltés")}
        hint={t("Az egészet letölti, nem csak azt, amit néztek. Így többet tudsz visszatölteni.")}
        checked={torrent.is_whole}
        onChange={(is_on) => whole.mutate({ params, body: { is_on } })}
      />
      <Result error={keep.error ?? whole.error} />
      <Details torrent={torrent} />
      <div className="row wrap">
        {torrent.page && <Elsewhere href={torrent.page}>{t("Megnyitás a trackeren")}</Elsewhere>}
        <DeleteTorrent torrent={torrent} />
      </div>
    </div>
  );
}

function seeding({ heeds_owed, is_owed, time_left }: Torrent): string {
  if (!heeds_owed) {
    return t("A hit and run figyelése ki van kapcsolva ennél a trackernél.");
  }
  if (is_owed) {
    return time_left
      ? t("Seedelni kell még: {time}.", { time: time_left })
      : t("A tracker szerint még seedelni kell.");
  }
  return is_owed === false ? t("Már nem kell seedelni.") : t("Még nem tudni, hogy meddig kell seedelni.");
}

function deletion({ is_kept, heeds_owed, is_owed, due_at }: Torrent): string {
  if (is_kept) {
    return t("Megtartod, ezért magától nem törlődik.");
  }
  if (!due_at) {
    return t("Nincs kitűzve, hogy mikor törlődjön.");
  }
  const isDue = Date.parse(due_at) <= Date.now();
  if (is_owed === false || !heeds_owed) {
    return isDue ? t("Hamarosan törlődik.") : t("Törlődik: {when}.", { when: until(due_at) });
  }
  return isDue ? t("Utána törlődik.") : t("Utána törlődik, de legkorábban {when}.", { when: until(due_at) });
}

function Details({ torrent }: { torrent: Torrent }) {
  const details = api.useQuery(
    "get",
    "/web/torrents/{info_hash}",
    { params: { path: { info_hash: torrent.info_hash } } },
    { refetchInterval: 3000 },
  );
  return (
    <Loaded query={details}>
      {(now) => (
        <>
          <dl className="numbers">
            <Fact label={t("Letöltve összesen")} value={size(now.downloaded)} />
            <Fact label={t("Feltöltve összesen")} value={size(now.uploaded)} />
            <Fact label={t("Arány")} value={ratio(now.uploaded, now.downloaded)} />
            <Fact label={t("Ennyi ideje seedel")} value={duration(now.seeding_seconds)} />
            <Fact label={t("Hozzáadva")} value={ago(now.added_at)} />
            <Fact
              label={t("Darabok")}
              value={`${now.pieces_done} / ${now.pieces} × ${size(now.piece_size)}`}
            />
            <Fact label={t("Kapcsolatok")} value={torrent.peers} />
            <Fact label={t("Seederek")} value={connected(now.connected_seeders, now.all_seeders)} />
            <Fact label={t("Letöltők")} value={connected(now.connected_downloaders, now.all_downloaders)} />
            <Fact label={t("Következő bejelentkezés")} value={duration(now.next_announce_seconds)} />
          </dl>
          <ul className="list">
            {now.trackers.map((tracker) => (
              <li key={tracker.host}>
                <div>
                  {tracker.host}
                  <small className={tracker.state === "fails" ? "error" : "hint"}>
                    {ANNOUNCING[tracker.state]} {tracker.message}
                  </small>
                </div>
              </li>
            ))}
          </ul>
          <p className="hint">{t("Azonosító: {hash}", { hash: torrent.info_hash })}</p>
          <details>
            <summary>{t("Fájlok ({count})", { count: now.files.length })}</summary>
            <ul className="list">
              {now.files.map((file) => (
                <li key={file.path}>
                  <div>
                    {file.path.replace(`${torrent.name}/`, "")}
                    <small className="hint">
                      {percent(file.done, file.size)}, {size(file.done)} / {size(file.size)}
                    </small>
                    <progress
                      max={file.size || 1}
                      value={file.size ? file.done : 1}
                      aria-label={t("Letöltve")}
                    />
                  </div>
                </li>
              ))}
            </ul>
          </details>
        </>
      )}
    </Loaded>
  );
}

const ANNOUNCING: Record<Schemas["Announcing"]["state"], string> = {
  works: t("A tracker válaszol."),
  fails: t("A tracker nem válaszol."),
  waits: t("Még nem jelentkezett be."),
};

function ratio(uploaded: number, downloaded: number): string {
  return downloaded > 0 ? (uploaded / downloaded).toLocaleString(locale, { maximumFractionDigits: 2 }) : "–";
}

function connected(count: number, all: number | null): string {
  return all === null ? String(count) : t("{count} (összesen {all})", { count, all });
}

function DeleteTorrent({ torrent }: { torrent: Torrent }) {
  const remove = api.useMutation("delete", "/web/torrents/{info_hash}");
  const warning = useRef<HTMLDialogElement>(null);
  // The server asks back like this if the torrent may still have to be seeded.
  const doubt = remove.error instanceof ApiError && remove.error.status === 409 ? remove.error.message : null;

  useEffect(() => {
    if (doubt) {
      warning.current?.showModal();
    }
  }, [doubt]);

  function send(confirmed: boolean) {
    remove.mutate({ params: { path: { info_hash: torrent.info_hash }, query: { confirmed } } });
  }

  return (
    <>
      <ConfirmButton
        label={remove.isPending ? t("Törlés…") : t("Törlés")}
        confirm={t("Törlés")}
        disabled={remove.isPending || torrent.in_use}
        question={t("Törlöd a lemezről? Ha újra megnéznéd, megint le kell tölteni.")}
        onConfirm={() => send(false)}
      />
      {!doubt && <Result error={remove.error} />}
      <dialog ref={warning} onCancel={() => remove.reset()}>
        <p>
          <strong>{doubt}</strong>
        </p>
        <p>{t("Ha most törlöd, a tracker hit and runként számíthatja.")}</p>
        <div className="row end">
          <button
            type="button"
            onClick={() => {
              warning.current?.close();
              remove.reset();
            }}
          >
            {t("Mégse")}
          </button>
          <button
            type="button"
            className="danger"
            onClick={() => {
              warning.current?.close();
              send(true);
            }}
          >
            {t("Törlés mégis")}
          </button>
        </div>
      </dialog>
    </>
  );
}
