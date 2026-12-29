import { useEffect, useRef, useState } from "react";
import { ApiError, api, type Schemas } from "../api";
import { ago, duration, moment, percent, size, until } from "../format";
import { Icon } from "../icons";
import { locale, t } from "../language";
import { Check, ConfirmButton, Elsewhere, Fact, Loaded, Question, Result } from "../ui";

export type Torrent = Schemas["TorrentView"];

// Every torrent is in exactly one of these, so their sizes add up. Each has a colour in the style sheet.
export type Group = "owed" | "unknown" | "settled" | "kept";

type Part = "overview" | "files" | "details";
const PARTS: { value: Part; label: string }[] = [
  { value: "overview", label: t("Áttekintés") },
  { value: "files", label: t("Fájlok") },
  { value: "details", label: t("Részletek") },
];

export function isActive({ in_use, download_rate, upload_rate }: Torrent): boolean {
  return in_use || download_rate + upload_rate > 0;
}

export function groupOf({ is_kept, heeds_owed, is_owed }: Torrent): Group {
  if (is_kept) {
    return "kept";
  }
  if (!heeds_owed || is_owed === false) {
    return "settled";
  }
  return is_owed ? "owed" : "unknown";
}

export function speed(rate: number): string {
  return `${size(rate)}/s`;
}

export function TorrentRow({ torrent }: { torrent: Torrent }) {
  const [isOpen, setOpen] = useState(false);
  const isComplete = torrent.size >= torrent.full_size;
  return (
    <li>
      <details
        onToggle={(event) => event.target === event.currentTarget && setOpen(event.currentTarget.open)}
      >
        <summary>
          <Ring done={torrent.size} size={torrent.full_size} />
          <span className="what">
            <strong>{torrent.name}</strong>
            <span className="facts">
              {torrent.tracker && <span className="tag tracker">{torrent.tracker}</span>}
              <span className="tag" title={t("A lemezen")}>
                ↓ {isComplete ? size(torrent.size) : `${size(torrent.size)} / ${size(torrent.full_size)}`}
              </span>
              <span className="tag" title={t("Feltöltött")}>
                ↑ {size(torrent.uploaded)}
              </span>
              {torrent.started_by && <span>{torrent.started_by}</span>}
              {torrent.in_use ? (
                <span className="moving">{t("most nézik")}</span>
              ) : (
                torrent.watched_at && <span>{t("nézve {when}", { when: ago(torrent.watched_at) })}</span>
              )}
              {torrent.download_rate > 0 && <span className="moving">↓ {speed(torrent.download_rate)}</span>}
              {torrent.upload_rate > 0 && <span className="moving">↑ {speed(torrent.upload_rate)}</span>}
            </span>
          </span>
          <span className="state">
            <span>
              <span className={`dot ${groupOf(torrent)}`} /> {seeding(torrent)}
            </span>
            <span className="hint">{deletion(torrent)}</span>
            <Timeline torrent={torrent} />
          </span>
          <span className="unfold">
            <Icon name="unfold" />
          </span>
        </summary>
        {isOpen && <OpenTorrent torrent={torrent} />}
      </details>
    </li>
  );
}

/** How much of it is downloaded. */
function Ring({ done, size }: { done: number; size: number }) {
  const part = size > 0 ? Math.min(done / size, 1) : 1;
  return (
    <span className={part < 1 ? "ring" : "ring whole"}>
      <svg viewBox="0 0 36 36" aria-hidden="true">
        <circle cx="18" cy="18" r="16" />
        <circle cx="18" cy="18" r="16" pathLength="1" strokeDasharray={`${part} 1`} />
      </svg>
      {percent(done, size)}
    </span>
  );
}

/** From when it was last watched until it may be deleted, with a mark at the present. */
function Timeline({ torrent }: { torrent: Torrent }) {
  const { watched_at, owed_until, due_at, is_kept } = torrent;
  if (is_kept || !watched_at || !(owed_until || due_at)) {
    return null; // it has no end
  }
  const now = Date.now();
  const start = Math.min(Date.parse(watched_at), now);
  const owed = owed_until ? Math.max(Date.parse(owed_until), now) : now;
  const end = Math.max(owed, due_at ? Date.parse(due_at) : now);
  const group = groupOf(torrent);
  // If it is not known how long it has to be seeded, nothing after the present is certain.
  const rest = owed_until ? "settled" : group === "settled" ? group : `${group} unsure`;
  return (
    <span className="timeline" aria-hidden="true">
      <span className="past" style={{ flexGrow: now - start }} />
      <span className="now" />
      {owed > now && <span className="owed" style={{ flexGrow: owed - now }} />}
      {end > owed && <span className={rest} style={{ flexGrow: end - owed }} />}
    </span>
  );
}

function OpenTorrent({ torrent }: { torrent: Torrent }) {
  const [shown, setShown] = useState<Part>("overview");
  return (
    <div className="stack">
      <fieldset className="tabs" aria-label={t("Melyik rész látszik")}>
        {PARTS.map(({ value, label }) => (
          <button key={value} type="button" aria-pressed={value === shown} onClick={() => setShown(value)}>
            {label}
          </button>
        ))}
      </fieldset>
      {shown === "overview" && <Overview torrent={torrent} />}
      {shown === "files" && <Files torrent={torrent} />}
      {shown === "details" && <Details torrent={torrent} />}
    </div>
  );
}

function Overview({ torrent }: { torrent: Torrent }) {
  const keep = api.useMutation("put", "/web/torrents/{info_hash}/kept");
  const { watched_at, owed_until, due_at, is_kept } = torrent;
  const isCertain = groupOf(torrent) === "settled";
  return (
    <>
      <p>{outlook(torrent)}</p>
      <ul className="facts">
        {watched_at && (
          <li>
            <span className="dot past" /> {t("Utoljára nézve")} <strong>{moment(watched_at)}</strong>
          </li>
        )}
        {owed_until && (
          <li>
            <span className="dot owed" /> {t("Eddig kell seedelni")} <strong>{moment(owed_until)}</strong>
          </li>
        )}
        {due_at && !is_kept && !isPast(torrent) && (
          <li>
            <span className="dot settled" /> {isCertain ? t("Törlés ekkor") : t("Legkorábbi törlés")}{" "}
            <strong>{moment(due_at)}</strong>
          </li>
        )}
      </ul>
      <Check
        label={t("Megtartom")}
        hint={t("Kivétel az automatikus törlés alól.")}
        checked={is_kept}
        onChange={(is_kept) =>
          keep.mutate({ params: { path: { info_hash: torrent.info_hash } }, body: { is_kept } })
        }
      />
      <Result error={keep.error} />
      <div className="row wrap">
        <DeleteTorrent torrent={torrent} />
        {torrent.page && <Elsewhere href={torrent.page}>{t("Megnyitás a trackeren")}</Elsewhere>}
      </div>
    </>
  );
}

/** In a few words, for the list. */
function seeding(torrent: Torrent): string {
  if (torrent.is_kept) {
    return t("Megtartom");
  }
  if (!torrent.heeds_owed) {
    return t("A hit and run nincs figyelve");
  }
  if (torrent.is_owed) {
    const time = timeLeft(torrent);
    return time ? t("Seedelni kell: {time}", { time }) : t("Még seedelni kell");
  }
  return torrent.is_owed === false ? t("Már nem kell seedelni") : t("Még nem tudni");
}

function deletion(torrent: Torrent): string {
  if (torrent.is_kept) {
    return t("magától nem törlődik");
  }
  if (!torrent.due_at) {
    return t("nincs kitűzve törlés");
  }
  if (isPast(torrent)) {
    return groupOf(torrent) === "settled" ? t("hamarosan törlődik") : t("utána törlődik");
  }
  return t("törlés {when}", { when: until(torrent.due_at) });
}

/** The same in whole sentences. */
function outlook(torrent: Torrent): string {
  return `${seedingSentence(torrent)} ${deletionSentence(torrent)}`;
}

function seedingSentence(torrent: Torrent): string {
  if (!torrent.heeds_owed) {
    return t("A hit and run figyelése ki van kapcsolva ennél a trackernél.");
  }
  if (torrent.is_owed) {
    const time = timeLeft(torrent);
    return time ? t("Seedelni kell még: {time}.", { time }) : t("A tracker szerint még seedelni kell.");
  }
  return torrent.is_owed === false
    ? t("Már nem kell seedelni.")
    : t("Még nem tudni, hogy meddig kell seedelni.");
}

function deletionSentence(torrent: Torrent): string {
  if (torrent.is_kept) {
    return t("Megtartod, ezért magától nem törlődik.");
  }
  if (!torrent.due_at) {
    return t("Nincs kitűzve, hogy mikor törlődjön.");
  }
  const when = until(torrent.due_at);
  if (groupOf(torrent) === "settled") {
    return isPast(torrent) ? t("Hamarosan törlődik.") : t("Törlődik: {when}.", { when });
  }
  return isPast(torrent) ? t("Utána törlődik.") : t("Utána törlődik, de legkorábban {when}.", { when });
}

/** Whether only the seeding keeps it from being deleted. */
function isPast({ due_at, owed_until }: Torrent): boolean {
  return Date.parse(due_at ?? "") <= Math.max(Date.now(), Date.parse(owed_until ?? "") || 0);
}

/** Counted from the tracker's last answer, or in the tracker's own words if they are not clear. */
function timeLeft({ owed_until, time_left }: Torrent): string | null {
  return owed_until ? duration((Date.parse(owed_until) - Date.now()) / 1000) : time_left;
}

function useDetails({ info_hash }: Torrent) {
  return api.useQuery(
    "get",
    "/web/torrents/{info_hash}",
    { params: { path: { info_hash } } },
    { refetchInterval: 3000 },
  );
}

function Files({ torrent }: { torrent: Torrent }) {
  const whole = api.useMutation("put", "/web/torrents/{info_hash}/whole");
  return (
    <>
      <Check
        label={t("Teljes letöltés")}
        hint={t("Az egészet letölti, nem csak azt, amit néztek. Így többet tudsz visszatölteni.")}
        checked={torrent.is_whole}
        onChange={(is_on) =>
          whole.mutate({ params: { path: { info_hash: torrent.info_hash } }, body: { is_on } })
        }
      />
      <Result error={whole.error} />
      <Loaded query={useDetails(torrent)}>
        {({ files }) => (
          <ul className="files">
            {files.map((file) => (
              <li key={file.path} className="file">
                <span>{file.path.replace(`${torrent.name}/`, "")}</span>
                <strong>
                  {percent(file.done, file.size)}, {size(file.size)}
                </strong>
                <progress max={file.size || 1} value={file.size ? file.done : 1} aria-label={t("Letöltve")} />
              </li>
            ))}
          </ul>
        )}
      </Loaded>
    </>
  );
}

function Details({ torrent }: { torrent: Torrent }) {
  return (
    <Loaded query={useDetails(torrent)}>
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
      <Question
        dialog={warning}
        confirm={t("Törlés mégis")}
        onConfirm={() => send(true)}
        onCancel={() => remove.reset()}
      >
        <p>
          <strong>{doubt}</strong>
        </p>
        <p>{t("Ha most törlöd, a tracker hit and runként számíthatja.")}</p>
      </Question>
    </>
  );
}
