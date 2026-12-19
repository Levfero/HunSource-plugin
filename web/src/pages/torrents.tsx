import { useEffect, useRef, useState } from "react";
import { ApiError, api, type Schemas } from "../api";
import { ago, duration, percent, size, until } from "../format";
import { locale, t } from "../language";
import { Card, Check, ConfirmButton, Elsewhere, Fact, Loaded, Page, Result } from "../ui";

type Torrent = Schemas["TorrentView"];

export function TorrentsPage() {
  const storage = api.useQuery("get", "/web/torrents", {}, { refetchInterval: 3000 });
  return (
    <Page
      title={t("Torrentek")}
      intro={t(
        "Amit megnéztetek, az itt marad és seedel. A szerver magától csak azt törli, amit a tracker szerint már nem kell seedelni.",
      )}
    >
      <Loaded query={storage}>
        {({ torrents, free_space }) => (
          <>
            <dl className="numbers">
              <Fact label={t("A lemezen")} value={size(sum(torrents, "size"))} />
              <Fact label={t("Szabad hely")} value={size(free_space)} />
              <Fact label={t("Letöltés")} value={`${size(sum(torrents, "download_rate"))}/s`} />
              <Fact label={t("Feltöltés")} value={`${size(sum(torrents, "upload_rate"))}/s`} />
            </dl>
            {torrents.length === 0 && <p className="hint">{t("Még nincs letöltött torrent.")}</p>}
            {torrents.map((torrent) => (
              <TorrentCard key={torrent.info_hash} torrent={torrent} />
            ))}
          </>
        )}
      </Loaded>
    </Page>
  );
}

function sum(torrents: Torrent[], key: "size" | "download_rate" | "upload_rate"): number {
  return torrents.reduce((total, torrent) => total + torrent[key], 0);
}

function TorrentCard({ torrent }: { torrent: Torrent }) {
  const [isOpen, setOpen] = useState(false);
  const keep = api.useMutation("put", "/web/torrents/{info_hash}/kept");
  const whole = api.useMutation("put", "/web/torrents/{info_hash}/whole");
  const isComplete = torrent.size >= torrent.full_size;
  return (
    <Card title={torrent.page ? <Elsewhere href={torrent.page}>{torrent.name}</Elsewhere> : torrent.name}>
      <p className="facts">
        <span>
          {isComplete ? size(torrent.size) : `${size(torrent.size)} / ${size(torrent.full_size)}`} (
          {percent(torrent.size, torrent.full_size)})
        </span>
        <span>{t("feltöltve {size}", { size: size(torrent.uploaded) })}</span>
        <span>{t("{count} kapcsolat", { count: torrent.peers })}</span>
        {torrent.tracker && <span>{torrent.tracker}</span>}
        <span>
          {torrent.in_use
            ? t("most nézik")
            : torrent.watched_at && t("nézve {when}", { when: ago(torrent.watched_at) })}
        </span>
      </p>
      <p>
        {seeding(torrent)} {deletion(torrent)}
      </p>
      <Check
        label={t("Megtartom")}
        hint={t("Kivétel az automatikus törlés alól.")}
        checked={torrent.is_kept}
        onChange={(is_kept) =>
          keep.mutate({ params: { path: { info_hash: torrent.info_hash } }, body: { is_kept } })
        }
      />
      <Check
        label={t("Teljes letöltés")}
        hint={t("Az egészet letölti, nem csak azt, amit néztek. Így többet tudsz visszatölteni.")}
        checked={torrent.is_whole}
        onChange={(is_on) =>
          whole.mutate({ params: { path: { info_hash: torrent.info_hash } }, body: { is_on } })
        }
      />
      <Result error={keep.error ?? whole.error} />
      <details
        onToggle={(event) => event.target === event.currentTarget && setOpen(event.currentTarget.open)}
      >
        <summary>{t("Részletek")}</summary>
        {isOpen && <Details torrent={torrent} />}
      </details>
      <DeleteTorrent torrent={torrent} />
    </Card>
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
