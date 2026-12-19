import { type FormEvent, useState } from "react";
import { api, type Schemas } from "../api";
import { t } from "../language";
import { Badge, Card, ConfirmButton, Elsewhere, Field, Loaded, Page, Result } from "../ui";
import { HttpsCard } from "./https";

type Policy = Schemas["Policy"];

export function ServerPage() {
  const settings = api.useQuery("get", "/web/settings");
  return (
    <Page title={t("Szerver")}>
      <Loaded query={settings}>
        {({ retention, limits, has_tmdb_key }) => (
          <>
            <StorageForm saved={retention} />
            <LimitsForm saved={limits} />
            <HttpsCard />
            <TmdbForm isOn={has_tmdb_key} />
          </>
        )}
      </Loaded>
    </Page>
  );
}

function StorageForm({ saved }: { saved: Policy }) {
  const [days, setDays] = useState(String(saved.keep_days));
  const [limit, setLimit] = useState(String(saved.max_storage_gb ?? ""));
  const save = api.useMutation("put", "/web/settings/retention");

  function submit(event: FormEvent) {
    event.preventDefault();
    save.mutate({ body: { keep_days: Number(days), max_storage_gb: limit ? Number(limit) : null } });
  }

  return (
    <Card title={t("Tárhely")}>
      <p>
        {t(
          "A szerver semmiképp nem törli, amit a tracker szerint még seedelni kell, és azt sem, amit három napon belül néztetek.",
        )}
      </p>
      <form onSubmit={submit} onChange={() => save.reset()}>
        <Field label={t("Ennyi napig maradjon meg, amit megnéztetek")}>
          {(field) => (
            <input
              {...field}
              required
              type="number"
              min={3}
              max={3650}
              value={days}
              onChange={(event) => setDays(event.target.value)}
            />
          )}
        </Field>
        <Field
          label={t("Legfeljebb ennyi helyet foglaljon (GiB)")}
          hint={t("Üresen nincs korlát. Fölötte a legrégebben nézettek hamarabb törlődnek.")}
        >
          {(field) => (
            <input
              {...field}
              type="number"
              min={1}
              max={1000000}
              value={limit}
              onChange={(event) => setLimit(event.target.value)}
            />
          )}
        </Field>
        <Result error={save.error} done={save.isSuccess && t("Elmentve.")} />
        <button type="submit" className="primary" disabled={save.isPending}>
          {t("Mentés")}
        </button>
      </form>
    </Card>
  );
}

function LimitsForm({ saved }: { saved: Schemas["Limits"] }) {
  const [download, setDownload] = useState(String(saved.download_mbps ?? ""));
  const [upload, setUpload] = useState(String(saved.upload_mbps ?? ""));
  const [connections, setConnections] = useState(String(saved.max_connections));
  const save = api.useMutation("put", "/web/settings/limits");

  function submit(event: FormEvent) {
    event.preventDefault();
    save.mutate({
      body: {
        download_mbps: download ? Number(download) : null,
        upload_mbps: upload ? Number(upload) : null,
        max_connections: Number(connections),
      },
    });
  }

  return (
    <Card title={t("Torrentforgalom")}>
      <p>
        {t(
          "Üresen nincs korlát. A feltöltés erős korlátozásával tovább tart, mire a trackeren letelik a seedelés.",
        )}
      </p>
      <form onSubmit={submit} onChange={() => save.reset()}>
        <div className="row wrap">
          <Field label={t("Letöltés (Mbit/s)")}>
            {(field) => (
              <input
                {...field}
                type="number"
                min={1}
                max={100000}
                value={download}
                onChange={(event) => setDownload(event.target.value)}
              />
            )}
          </Field>
          <Field label={t("Feltöltés (Mbit/s)")}>
            {(field) => (
              <input
                {...field}
                type="number"
                min={1}
                max={100000}
                value={upload}
                onChange={(event) => setUpload(event.target.value)}
              />
            )}
          </Field>
          <Field label={t("Kapcsolatok száma")}>
            {(field) => (
              <input
                {...field}
                required
                type="number"
                min={20}
                max={5000}
                value={connections}
                onChange={(event) => setConnections(event.target.value)}
              />
            )}
          </Field>
        </div>
        <Result error={save.error} done={save.isSuccess && t("Elmentve.")} />
        <button type="submit" className="primary" disabled={save.isPending}>
          {t("Mentés")}
        </button>
      </form>
    </Card>
  );
}

function TmdbForm({ isOn }: { isOn: boolean }) {
  const [key, setKey] = useState("");
  const save = api.useMutation("put", "/web/settings/tmdb", { onSuccess: () => setKey("") });

  function submit(event: FormEvent) {
    event.preventDefault();
    save.mutate({ body: { api_key: key.trim() } });
  }

  return (
    <Card title="TMDb">
      <p>
        {t("Ingyenes kulccsal több magyar sorozatot talál meg.")}{" "}
        <Elsewhere href="https://www.themoviedb.org/settings/api">{t("Itt kérhetsz egyet.")}</Elsewhere>
      </p>
      {isOn ? <Badge>{t("Aktív")}</Badge> : <p className="hint">{t("Nincs bekapcsolva.")}</p>}
      <form onSubmit={submit}>
        <Field label={isOn ? t("Másik kulcs") : t("API-kulcs")}>
          {(field) => (
            <input
              {...field}
              required
              type="password"
              autoComplete="new-password"
              value={key}
              onChange={(event) => setKey(event.target.value)}
            />
          )}
        </Field>
        <Result error={save.error} done={save.isSuccess && t("Elmentve.")} />
        <div className="row">
          <button type="submit" className="primary" disabled={save.isPending}>
            {t("Mentés")}
          </button>
          {isOn && (
            <ConfirmButton
              label={t("Kikapcsolás")}
              confirm={t("Kikapcsolás")}
              question={t("A szerver elfelejti a kulcsot.")}
              onConfirm={() => save.mutate({ body: { api_key: null } })}
            />
          )}
        </div>
      </form>
    </Card>
  );
}
