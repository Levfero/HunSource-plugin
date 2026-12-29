import { useEffect, useRef, useState } from "react";
import { ApiError, api, type Schemas } from "../api";
import { type Part, PartsBar, Ring } from "../charts";
import { ago, duration, moment, percent, size, until } from "../format";
import { Icon } from "../icons";
import { locale, t } from "../language";
import { trackerColour } from "../trackers";
import { Check, ConfirmButton, Elsewhere, Fact, Loaded, Question, Result, Tabs } from "../ui";

export type Torrent = Schemas["TorrentView"];

/** How a torrent stands now. The names are classes too, for the colours. */
export type Fate = "owed" | "unknown" | "due" | "manual" | "kept";
export const FATES: Record<Fate, string> = {
  owed: t("Még seedelni kell"),
  unknown: t("Még nem tudni"),
  due: t("Magától törlődik"),
  manual: t("Kézzel törölhető"),
  kept: t("Megtartom"),
};
export const ALL_FATES = Object.keys(FATES) as Fate[];

/** How much of it is here. The names are classes too, for the colours. */
type Progress = "loading" | "part" | "loaded";
const PROGRESS: Record<Progress, string> = {
  loading: t("Letöltés alatt"),
  part: t("Részben letöltve"), // only what was watched
  loaded: t("Letöltve"),
};

export function fateOf({ is_owed, is_kept, heeds_owed, due_at }: Torrent): Fate {
  if (is_kept) {
    return "kept";
  }
  if (is_owed) {
    return "owed";
  }
  if (heeds_owed && is_owed === null) {
    return "unknown";
  }
  return due_at ? "due" : "manual";
}

export function rate({ download_rate, upload_rate }: Torrent): number {
  return download_rate + upload_rate;
}

export function speed(rate: number): string {
  return `${size(rate)}/s`;
}

function progressOf({ size, full_size, download_rate, in_use, is_whole }: Torrent): Progress {
  if (size >= full_size) {
    return "loaded";
  }
  return download_rate > 0 || in_use || is_whole ? "loading" : "part";
}

/** How long it still has to be seeded, in milliseconds; 0 if the tracker has not told it clearly. */
function owedFor({ owed_until }: Torrent): number {
  return owed_until ? Math.max(Date.parse(owed_until) - Date.now(), 0) : 0;
}

/** How long it stays after the seeding, in milliseconds; 0 if it goes right then, or not by its age at all. */
function staysFor(torrent: Torrent): number {
  const { is_kept, due_at } = torrent;
  return is_kept || !due_at ? 0 : Math.max(Date.parse(due_at) - Date.now() - owedFor(torrent), 0);
}

/** Counted from the tracker's last answer, or in the tracker's own words if they are not clear. */
function timeLeft(torrent: Torrent): string | null {
  return torrent.owed_until ? duration(owedFor(torrent) / 1000) : torrent.time_left;
}

export function TorrentRow({ torrent }: { torrent: Torrent }) {
  const [isOpen, setOpen] = useState(false);
  const progress = progressOf(torrent);
  return (
    <li>
      <details
        onToggle={(event) => event.target === event.currentTarget && setOpen(event.currentTarget.open)}
      >
        <summary>
          <Ring
            done={torrent.size}
            all={torrent.full_size}
            label={t("Letöltve: {percent}", { percent: percent(torrent.size, torrent.full_size) })}
          />
          <span className="what">
            <strong>{torrent.name}</strong>
            <span className="facts">
              {torrent.tracker && (
                <span className="tag tinted" style={trackerColour(torrent.tracker)}>
                  {torrent.tracker}
                </span>
              )}
              <Moved
                kind={progress}
                word={PROGRESS[progress]}
                arrow="↓"
                amount={
                  progress === "loaded"
                    ? size(torrent.size)
                    : `${size(torrent.size)} / ${size(torrent.full_size)}`
                }
                rate={torrent.download_rate}
              />
              <Moved
                kind={torrent.upload_rate > 0 ? "up" : "idle"}
                word={t("Feltöltve")}
                arrow="↑"
                amount={size(torrent.uploaded)}
                rate={torrent.upload_rate}
              />
              {torrent.in_use ? (
                <span className="moving">{t("most nézik")}</span>
              ) : (
                torrent.watched_at && <span>{t("nézve {when}", { when: ago(torrent.watched_at) })}</span>
              )}
            </span>
          </span>
          <span className="fate">
            <span className="ends">
              <span>
                <span className={`key ${fateOf(torrent)}`} />
                {fateLabel(torrent)}
              </span>
              <span className="hint">{deletionLabel(torrent)}</span>
            </span>
            <PartsBar parts={timeline(torrent)} />
            <GivenBack torrent={torrent} />
          </span>
          <span className="chevron">
            <Icon name="chevron" />
          </span>
        </summary>
        {isOpen && <OpenTorrent torrent={torrent} />}
      </details>
    </li>
  );
}

/** How much was given back of what is here. Only to look at: the time of the deletion does not depend on it. */
function GivenBack({ torrent: { uploaded, size } }: { torrent: Torrent }) {
  if (size === 0) {
    return null;
  }
  return (
    <span className="back">
      <progress max={size} value={Math.min(uploaded, size)} aria-hidden="true" />
      <span className="hint">{t("visszatöltve {percent}", { percent: percent(uploaded, size) })}</span>
    </span>
  );
}

/** How much has gone one way, and how fast it goes now. It only has a colour if there is something to see. */
function Moved(props: { kind: string; word: string; arrow: string; amount: string; rate: number }) {
  const { kind, word, arrow, amount, rate } = props;
  return (
    <span className={`tag ${kind}`} title={word}>
      <span role="img" aria-label={word}>
        {arrow}
      </span>{" "}
      <strong>{amount}</strong>
      {(rate > 0 || kind === "loading") && ` · ${speed(rate)}`}
    </span>
  );
}

function fateLabel(torrent: Torrent): string {
  const fate = fateOf(torrent);
  const time = timeLeft(torrent);
  return fate === "owed" && time ? t("Seedelni kell: {time}", { time }) : FATES[fate];
}

function deletionLabel(torrent: Torrent): string {
  const { is_kept, due_at } = torrent;
  if (is_kept || !due_at) {
    return "";
  }
  const isFree = fateOf(torrent) === "due";
  if (staysFor(torrent) === 0) {
    return isFree ? t("hamarosan törlődik") : t("utána törlődik");
  }
  // Without a time from the tracker, it may have to stay longer.
  return isFree || owedFor(torrent) > 0
    ? t("törlés {when}", { when: until(due_at) })
    : t("törlés legkorábban {when}", { when: until(due_at) });
}

/** From the last watching to the deletion: what has passed, what has to be seeded, and what is left after that. */
function timeline(torrent: Torrent): Part[] {
  const { watched_at } = torrent;
  const now = Date.now();
  const owed = owedFor(torrent);
  const rest = staysFor(torrent);
  if (!watched_at || owed + rest === 0) {
    return [];
  }
  const passed = { kind: "passed", amount: Math.max(now - Date.parse(watched_at), 0) };
  if (owed === 0) {
    // If the tracker has not told a time, nobody knows where the seeding ends, so all of it has that colour.
    return [passed, { kind: fateOf(torrent), amount: rest, now: true }];
  }
  return [passed, { kind: "owed", amount: owed, now: true }, { kind: "due", amount: rest }];
}

type OpenTab = "overview" | "files" | "details";
const OPEN_TABS: { value: OpenTab; label: string }[] = [
  { value: "overview", label: t("Áttekintés") },
  { value: "files", label: t("Fájlok") },
  { value: "details", label: t("Részletek") },
];

function OpenTorrent({ torrent }: { torrent: Torrent }) {
  const [tab, setTab] = useState<OpenTab>("overview");
  return (
    <div className="stack">
      <Tabs label={torrent.name} tabs={OPEN_TABS} value={tab} onChange={setTab} />
      {tab === "overview" && <Overview torrent={torrent} />}
      {tab === "files" && <Files torrent={torrent} />}
      {tab === "details" && <Details torrent={torrent} />}
    </div>
  );
}

function Overview({ torrent }: { torrent: Torrent }) {
  const keep = api.useMutation("put", "/web/torrents/{info_hash}/kept");
  const params = { path: { info_hash: torrent.info_hash } };
  return (
    <>
      <Milestones torrent={torrent} />
      <Check
        label={t("Megtartom")}
        hint={t("Kivétel az automatikus törlés alól.")}
        checked={torrent.is_kept}
        onChange={(is_kept) => keep.mutate({ params, body: { is_kept } })}
      />
      <Result error={keep.error} />
      <div className="row wrap">
        <DeleteTorrent torrent={torrent} />
        {torrent.page && <Elsewhere href={torrent.page}>{t("Megnyitás a trackeren")}</Elsewhere>}
      </div>
    </>
  );
}

/** The ends of the timeline, with their dates. */
function Milestones({ torrent }: { torrent: Torrent }) {
  const { watched_at, owed_until, due_at } = torrent;
  return (
    <div className="column">
      <p>
        {seeding(torrent)} {deletion(torrent)}
      </p>
      <ul className="legend">
        {watched_at && (
          <li>
            <span className="key passed" />
            {t("Utoljára nézve")} <strong>{moment(watched_at)}</strong>
          </li>
        )}
        {owed_until && (
          <li>
            <span className="key owed" />
            {t("Eddig kell seedelni")} <strong>{moment(owed_until)}</strong>
          </li>
        )}
        {due_at && staysFor(torrent) > 0 && (
          <li>
            <span className="key due" />
            {t("Legkorábbi törlés")} <strong>{moment(due_at)}</strong>
          </li>
        )}
      </ul>
    </div>
  );
}

function seeding(torrent: Torrent): string {
  const { heeds_owed, is_owed } = torrent;
  const time = timeLeft(torrent);
  if (!heeds_owed) {
    return t("A hit and run figyelése ki van kapcsolva ennél a trackernél.");
  }
  if (is_owed) {
    return time ? t("Seedelni kell még: {time}.", { time }) : t("A tracker szerint még seedelni kell.");
  }
  return is_owed === false ? t("Már nem kell seedelni.") : t("Még nem tudni, hogy meddig kell seedelni.");
}

function deletion(torrent: Torrent): string {
  const { is_kept, due_at } = torrent;
  if (is_kept) {
    return t("Megtartod, ezért magától nem törlődik.");
  }
  if (!due_at) {
    return t("Nincs kitűzve, hogy mikor törlődjön.");
  }
  const isDue = staysFor(torrent) === 0;
  if (fateOf(torrent) === "due") {
    return isDue ? t("Hamarosan törlődik.") : t("Törlődik: {when}.", { when: until(due_at) });
  }
  return isDue ? t("Utána törlődik.") : t("Utána törlődik, de legkorábban {when}.", { when: until(due_at) });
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
  const params = { path: { info_hash: torrent.info_hash } };
  return (
    <>
      <Check
        label={t("Teljes letöltés")}
        hint={t("Az egészet letölti, nem csak azt, amit néztek. Így többet tudsz visszatölteni.")}
        checked={torrent.is_whole}
        onChange={(is_on) => whole.mutate({ params, body: { is_on } })}
      />
      <Result error={whole.error} />
      <Loaded query={useDetails(torrent)}>
        {({ files }) => (
          <div className="column">
            {files.map((file) => (
              <Meter
                key={file.path}
                label={file.path.replace(`${torrent.name}/`, "")}
                value={`${percent(file.done, file.size)}, ${size(file.size)}`}
                done={file.done}
                all={file.size}
              />
            ))}
          </div>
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
          <Meter
            label={t("Visszatöltve")}
            value={`${size(now.uploaded)} / ${size(now.downloaded)}`}
            done={now.uploaded}
            all={now.downloaded || 1} // while nothing has come, there is nothing to give back either
          />
          <dl className="numbers">
            <Fact label={t("Arány")} value={ratio(now.uploaded, now.downloaded)} />
            <Fact label={t("Ennyi ideje seedel")} value={duration(now.seeding_seconds)} />
            <Fact label={t("Hozzáadva")} value={ago(now.added_at)} />
            {torrent.started_by && <Fact label={t("Felhasználó")} value={torrent.started_by} />}
            <Fact label={t("Seederek")} value={connected(now.connected_seeders, now.all_seeders)} />
            <Fact label={t("Letöltők")} value={connected(now.connected_downloaders, now.all_downloaders)} />
            <Fact label={t("Kapcsolatok")} value={torrent.peers} />
            <Fact
              label={t("Darabok")}
              value={`${now.pieces_done} / ${now.pieces} × ${size(now.piece_size)}`}
            />
            <Fact label={t("Következő bejelentkezés")} value={duration(now.next_announce_seconds)} />
          </dl>
          {now.trackers.map((tracker) => (
            <p key={tracker.host}>
              {tracker.host}{" "}
              <small className={tracker.state === "fails" ? "error" : "hint"}>
                {ANNOUNCING[tracker.state]} {tracker.message}
              </small>
            </p>
          ))}
          <p className="hint">{t("Azonosító: {hash}", { hash: torrent.info_hash })}</p>
        </>
      )}
    </Loaded>
  );
}

function Meter({ label, value, done, all }: { label: string; value: string; done: number; all: number }) {
  return (
    <div className="meter">
      <span className="ends">
        <span>{label}</span>
        <strong>{value}</strong>
      </span>
      <progress max={all || 1} value={all ? Math.min(done, all) : 1} aria-label={label} />
    </div>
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
