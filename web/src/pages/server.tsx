import { type FormEvent, useState } from "react";
import { api, type Schemas } from "../api";
import { t } from "../language";
import {
  Badge,
  Card,
  Check,
  ConfirmButton,
  Elsewhere,
  Field,
  Loaded,
  Page,
  Radio,
  Result,
  Select,
} from "../ui";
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

type Stay = "owed" | "days" | "always";

const HOURS = Array.from({ length: 24 }, (_, hour) => ({
  value: String(hour),
  label: `${String(hour).padStart(2, "0")}:00`,
}));

function StorageForm({ saved }: { saved: Policy }) {
  const [stay, setStay] = useState<Stay>(
    saved.keep_days === null ? "always" : saved.keep_days === 0 ? "owed" : "days",
  );
  const [days, setDays] = useState(String(saved.keep_days || 14));
  const [isLimited, setLimited] = useState(saved.max_storage_gb !== null);
  const [limit, setLimit] = useState(String(saved.max_storage_gb ?? ""));
  const [hour, setHour] = useState(String(saved.cleanup_hour));
  const save = api.useMutation("put", "/web/settings/retention");

  function submit(event: FormEvent) {
    event.preventDefault();
    const keep_days = { owed: 0, days: Number(days), always: null }[stay];
    save.mutate({
      body: { keep_days, max_storage_gb: isLimited ? Number(limit) : null, cleanup_hour: Number(hour) },
    });
  }

  return (
    <Card title={t("Tárhely")}>
      <form onSubmit={submit} onChange={() => save.reset()}>
        <fieldset className="options">
          <legend>{t("Meddig maradjon meg, amit megnéztetek?")}</legend>
          <Radio
            name="stay"
            label={t("Csak amíg seedelni kell")}
            hint={t("Ha a tracker már nem kéri, törlődik. A nézés utáni egy napban még nem.")}
            checked={stay === "owed"}
            onChoose={() => setStay("owed")}
          />
          <Radio
            name="stay"
            label={t("Az utolsó nézés után még ennyi napig")}
            hint={t("Tovább is, ha a tracker miatt még seedelni kell.")}
            checked={stay === "days"}
            onChoose={() => setStay("days")}
          />
          {stay === "days" && (
            <input
              required
              className="of-option"
              type="number"
              min={1}
              max={3650}
              aria-label={t("Napok száma")}
              value={days}
              onChange={(event) => setDays(event.target.value)}
            />
          )}
          <Radio
            name="stay"
            label={t("Amíg kézzel nem törlöm")}
            checked={stay === "always"}
            onChoose={() => setStay("always")}
          />
        </fieldset>
        <Check
          label={t("Legfeljebb ennyi helyet foglaljon (GiB)")}
          hint={t("Fölötte a legrégebben nézettek hamarabb törlődnek, ha már nem kell seedelni őket.")}
          checked={isLimited}
          onChange={setLimited}
        />
        {isLimited && (
          <input
            required
            className="of-option"
            type="number"
            min={1}
            max={1000000}
            aria-label={t("Legfeljebb ennyi helyet foglaljon (GiB)")}
            value={limit}
            onChange={(event) => setLimit(event.target.value)}
          />
        )}
        <Field
          label={t("A napi törlés ideje")}
          hint={t("Magától csak ekkor töröl. Ha éppen nem fut a szerver, a következő indulása után pótolja.")}
        >
          {(field) => <Select {...field} options={HOURS} value={hour} onChange={setHour} />}
        </Field>
        <p className="hint">
          {t(
            "Amit a tracker szerint még seedelni kell, azt a szerver semmiképp nem törli. Egy friss letöltés késve is felkerülhet a tracker listájára, ezért amit ott még nem látott, azt három napig őrzi. Egy-egy torrentet a Torrentek oldalon tarthatsz meg.",
          )}
        </p>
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
