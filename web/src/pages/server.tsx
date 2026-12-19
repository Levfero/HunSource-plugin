import { type FormEvent, useState } from "react";
import { api, type Schemas } from "../api";
import { Badge, Card, ConfirmButton, Field, Loaded, Page, Result } from "../ui";
import { HttpsCard } from "./https";

type Policy = Schemas["Policy"];

export function ServerPage() {
  const settings = api.useQuery("get", "/web/settings");
  return (
    <Page title="Szerver">
      <Loaded query={settings}>
        {({ retention, has_tmdb_key }) => (
          <>
            <StorageForm saved={retention} />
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
    <Card title="Tárhely">
      <p>
        A szerver semmiképp nem törli, amit a tracker szerint még seedelni kell, és azt sem, amit három napon
        belül néztetek.
      </p>
      <form onSubmit={submit} onChange={() => save.reset()}>
        <Field label="Ennyi napig maradjon meg, amit megnéztetek">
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
          label="Legfeljebb ennyi helyet foglaljon (GiB)"
          hint="Üresen nincs korlát. Fölötte a legrégebben nézettek hamarabb törlődnek."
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
        <Result error={save.error} done={save.isSuccess && "Elmentve."} />
        <button type="submit" className="primary" disabled={save.isPending}>
          Mentés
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
        Ingyenes kulccsal több magyar sorozatot talál meg.{" "}
        <a href="https://www.themoviedb.org/settings/api" target="_blank" rel="noreferrer">
          Itt kérhetsz egyet.
        </a>
      </p>
      {isOn ? <Badge>Aktív</Badge> : <p className="hint">Nincs bekapcsolva.</p>}
      <form onSubmit={submit}>
        <Field label={isOn ? "Másik kulcs" : "API-kulcs"}>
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
        <Result error={save.error} done={save.isSuccess && "Elmentve."} />
        <div className="row">
          <button type="submit" className="primary" disabled={save.isPending}>
            Mentés
          </button>
          {isOn && (
            <ConfirmButton
              label="Kikapcsolás"
              confirm="Kikapcsolás"
              question="A szerver elfelejti a kulcsot."
              onConfirm={() => save.mutate({ body: { api_key: null } })}
            />
          )}
        </div>
      </form>
    </Card>
  );
}
