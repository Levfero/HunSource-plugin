import { useEffect, useRef } from "react";
import { ApiError, api, type Schemas } from "../api";
import { ago, size } from "../format";
import { t } from "../language";
import { Card, Check, ConfirmButton, Loaded, Page, Result } from "../ui";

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

function Fact({ label, value }: { label: string; value: string }) {
  return (
    <div>
      <dt>{label}</dt>
      <dd>{value}</dd>
    </div>
  );
}

function TorrentCard({ torrent }: { torrent: Torrent }) {
  const isComplete = torrent.size >= torrent.full_size;
  const keep = api.useMutation("put", "/web/torrents/{info_hash}/kept");
  return (
    <Card title={torrent.name}>
      <p className="facts">
        <span>{isComplete ? size(torrent.size) : `${size(torrent.size)} / ${size(torrent.full_size)}`}</span>
        <span>{t("feltöltve {size}", { size: size(torrent.uploaded) })}</span>
        <span>{t("{count} kapcsolat", { count: torrent.peers })}</span>
        {torrent.tracker_id && <span>{torrent.tracker_id}</span>}
        <span>
          {torrent.in_use
            ? t("most nézik")
            : torrent.watched_at && t("nézve {when}", { when: ago(torrent.watched_at) })}
        </span>
      </p>
      <Check
        label={t("Ne törlődjön magától")}
        checked={torrent.is_kept}
        onChange={(is_kept) =>
          keep.mutate({ params: { path: { info_hash: torrent.info_hash } }, body: { is_kept } })
        }
      />
      <Result error={keep.error} />
      <DeleteTorrent torrent={torrent} />
    </Card>
  );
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
