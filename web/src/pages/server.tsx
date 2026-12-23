import { type SubmitEvent, useState } from "react";
import { api, type Schemas } from "../api";
import { IS_DEMO } from "../demo";
import { ago, size } from "../format";
import { t } from "../language";
import { Help } from "../puli";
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
import { CleanUpNow } from "./torrents";

type Policy = Schemas["Policy"];

export function ServerPage() {
  const settings = api.useQuery("get", "/web/settings");
  return (
    <Page isWide title={t("Szerver")}>
      <Loaded query={settings}>
        {({ retention, limits, connection, has_tmdb_key, has_torbox_key, torbox_uploads }) => (
          <div className="columns">
            <div>
              <StorageForm saved={retention} />
              <Traffic limits={limits} connection={connection} />
            </div>
            <div>
              <HttpsCard />
              <Backups />
              <TmdbForm isOn={has_tmdb_key} />
              <TorBoxCard isOn={has_torbox_key} uploads={torbox_uploads} />
              <Restart />
            </div>
          </div>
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

  function submit(event: SubmitEvent) {
    event.preventDefault();
    const keep_days = { owed: 0, days: Number(days), always: null }[stay];
    save.mutate({
      body: { keep_days, max_storage_gb: isLimited ? Number(limit) : null, cleanup_hour: Number(hour) },
    });
  }

  return (
    <Card
      title={t("Tárhely")}
      aside={
        <Help about={t("Mikor töröl a szerver?")}>
          <p>
            {t(
              "Naponta egyszer, a beállított órában megkérdezi a trackereket, hogy mit kell még seedelni. Amit kell, azt semmiképp nem törli, és ha egy tracker nem válaszol, onnan semmit nem töröl.",
            )}
          </p>
          <p>
            {t(
              "Egy friss letöltés késve is felkerülhet a tracker listájára. Ezért amit ott még nem látott, azt három napig akkor is megtartja, ha minden más szerint mehetne.",
            )}
          </p>
          <p>
            {t(
              "Ha egy torrentet végleg meg akarsz tartani, jelöld be nála a Torrentek oldalon, hogy „Megtartom”.",
            )}
          </p>
        </Help>
      }
    >
      <form onSubmit={submit} onChange={() => save.reset()}>
        <fieldset className="options">
          <legend>{t("Meddig maradjon meg, amit megnéztetek?")}</legend>
          <Radio
            name="stay"
            label={t("Csak amíg seedelni kell")}
            hint={t("Ha a tracker már nem kéri, a következő takarításkor törlődik.")}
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
          {t("Amit a tracker szerint még seedelni kell, azt a szerver semmiképp nem törli.")}
        </p>
        <Result error={save.error} done={save.isSuccess && t("Elmentve.")} />
        <button type="submit" className="primary" disabled={save.isPending}>
          {t("Mentés")}
        </button>
      </form>
      <CleanUpNow />
    </Card>
  );
}

function Backups() {
  const backups = api.useQuery("get", "/web/backups");
  const make = api.useMutation("post", "/web/backups");
  return (
    <Card
      title={t("Biztonsági mentés")}
      aside={
        <Help about={t("Mi van a mentésben?")}>
          <p>
            {t(
              "Minden, amit nem lehet újra letölteni: a felhasználók, a beállítások, a trackerek fiókjai, az előzmények és a lejátszó címei. A letöltött filmek nincsenek benne.",
            )}
          </p>
          <p>
            {t(
              "A szerver naponta készít egyet, és frissítés előtt is. Az utolsó hét napét tartja meg. Néha tölts le egyet más gépre is, mert a lemez hibája a mentéseket is elviheti.",
            )}
          </p>
          <p>{t("Visszaállítani a README leírása szerint lehet, leállított szerverrel.")}</p>
        </Help>
      }
    >
      <p>{t("A jelszavaid is benne vannak, ezért ne oszd meg senkivel.")}</p>
      <Loaded query={backups}>
        {(list) =>
          list.length === 0 ? (
            <p className="hint">{t("Még nincs mentés. Az első indulás után öt perccel készül el.")}</p>
          ) : (
            <ul className="list">
              {list.map((backup) => (
                <li key={backup.name}>
                  <div>
                    {ago(backup.at)}
                    <small className="hint">{size(backup.size)}</small>
                  </div>
                  {IS_DEMO ? (
                    <button type="button" disabled>
                      {t("Letöltés")}
                    </button>
                  ) : (
                    <a className="button" href={`/web/backups/${backup.name}`} download={backup.name}>
                      {t("Letöltés")}
                    </a>
                  )}
                </li>
              ))}
            </ul>
          )
        }
      </Loaded>
      <Result error={make.error} done={make.isSuccess && t("Elkészült.")} />
      <button type="button" disabled={make.isPending} onClick={() => make.mutate({})}>
        {make.isPending ? t("Mentés…") : t("Mentés most")}
      </button>
    </Card>
  );
}

function Traffic(props: { limits: Schemas["Limits"]; connection: Schemas["Connection"] }) {
  return (
    <Card
      title={t("Torrentforgalom")}
      aside={
        <Help about={t("Mekkora korlátot adj meg?")}>
          <p>
            {t(
              "Ha feltöltés közben lassú a többi eszközöd internete, a feltöltésnek add meg a csomagod feltöltési sebességének nagyjából 80 százalékát.",
            )}
          </p>
          <p>
            {t(
              "A szolgáltatók Mbit/s-ban adják meg a sebességet, itt is ez kell. 8 Mbit/s nagyjából 1 MB másodpercenként.",
            )}
          </p>
          <p>
            {t(
              "Ha a routered sok kapcsolattól lefagy vagy belassul, vidd lejjebb a kapcsolatok számát, például 100-ra.",
            )}
          </p>
        </Help>
      }
    >
      <p>
        {t(
          "Üresen nincs korlát. A feltöltés erős korlátozásával tovább tart, mire a trackeren letelik a seedelés.",
        )}
      </p>
      <LimitsForm saved={props.limits} />
      <details>
        <summary>{t("Kapcsolódás a többi letöltőhöz")}</summary>
        <ConnectionForm saved={props.connection} />
      </details>
    </Card>
  );
}

function LimitsForm({ saved }: { saved: Schemas["Limits"] }) {
  const [download, setDownload] = useState(String(saved.download_mbps ?? ""));
  const [upload, setUpload] = useState(String(saved.upload_mbps ?? ""));
  const [connections, setConnections] = useState(String(saved.max_connections));
  const save = api.useMutation("put", "/web/settings/limits");

  function submit(event: SubmitEvent) {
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
  );
}

function ConnectionForm({ saved }: { saved: Schemas["Connection"] }) {
  const [wanted, setWanted] = useState(saved);
  const save = api.useMutation("put", "/web/settings/connection");

  function set(change: Partial<Schemas["Connection"]>) {
    setWanted({ ...wanted, ...change });
    save.reset();
  }

  function submit(event: SubmitEvent) {
    event.preventDefault();
    save.mutate({ body: wanted });
  }

  return (
    <form onSubmit={submit}>
      <p className="hint">
        {t("Alapból a legtöbb hálózaton ez a leggyorsabb. Csak akkor állítsd át, ha tudod, miért kell.")}
      </p>
      <Field
        label={t("Port")}
        hint={t(
          "Üresen az indításkor megadott, általában a 6881. Dockerben a compose.yaml fájlban is át kell írni.",
        )}
      >
        {(field) => (
          <input
            {...field}
            type="number"
            min={1024}
            max={65535}
            value={wanted.port ?? ""}
            onChange={(event) => set({ port: event.target.valueAsNumber || null })}
          />
        )}
      </Field>
      <Check
        label={t("Port megnyitása a routeren (UPnP)")}
        hint={t("Megkéri a routert, hogy engedje be a letöltőket. Dockerben általában nem működik.")}
        checked={wanted.forwards_port}
        onChange={(forwards_port) => set({ forwards_port })}
      />
      <Field label={t("Titkosítás")}>
        {(field) => (
          <Select
            {...field}
            options={[
              { value: "allowed", label: t("Engedélyezve (ajánlott)") },
              { value: "required", label: t("Kötelező, kevesebb kapcsolattal") },
              { value: "off", label: t("Kikapcsolva") },
            ]}
            value={wanted.encryption}
            onChange={(encryption) => set({ encryption })}
          />
        )}
      </Field>
      <Check
        label="uTP"
        hint={t("Előreengedi a hálózat többi forgalmát. Kikapcsolva csak TCP-t használ.")}
        checked={wanted.utp}
        onChange={(utp) => set({ utp })}
      />
      <p className="hint">
        {t("Bekapcsolt VPN mellett a port, a UPnP és az uTP nem számít: minden az alagúton megy át.")}
      </p>
      <Result error={save.error} done={save.isSuccess && t("Elmentve.")} />
      <button type="submit" className="primary" disabled={save.isPending}>
        {t("Mentés")}
      </button>
    </form>
  );
}

function TmdbForm({ isOn }: { isOn: boolean }) {
  const [key, setKey] = useState("");
  const save = api.useMutation("put", "/web/settings/tmdb", { onSuccess: () => setKey("") });

  function submit(event: SubmitEvent) {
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

function TorBoxCard({ isOn, uploads }: { isOn: boolean; uploads: string[] }) {
  const [key, setKey] = useState("");
  const save = api.useMutation("put", "/web/settings/torbox", { onSuccess: () => setKey("") });

  function submit(event: SubmitEvent) {
    event.preventDefault();
    save.mutate({ body: { api_key: key.trim() } });
  }

  return (
    <Card
      title="TorBox"
      aside={
        <Help about={t("Mire jó a TorBox?")}>
          <p>
            {t(
              "Ha egy torrent már megvan a TorBoxon, a videó onnan indul: nem foglal helyet a szerveren, és seedelni sem kell. Ha nincs meg, minden úgy megy, mint nélküle.",
            )}
          </p>
          <p>
            {t(
              "Ha egy trackernél bekapcsolod a feltöltést, a szerver átadja a TorBoxnak, amit onnan elindítasz és náluk még nincs meg. Így legközelebb már onnan indulhat, neked és másnak is.",
            )}
          </p>
        </Help>
      }
    >
      <p>
        {t(
          "Ha van TorBox-előfizetésed, a náluk már meglévő videók azonnal indulnak, és nem foglalnak helyet a szervereden.",
        )}{" "}
        <Elsewhere href="https://torbox.app/subscription?referral=db76d5fe-e18b-4393-9a81-c7412acf23d0">
          {t("A TorBox oldala (ajánlói link)")}
        </Elsewhere>
      </p>
      <p>
        {t(
          "A szerver fel is töltheti azt, amit elindítasz és náluk még nincs meg. Ez trackerenként kapcsolható be; érdemes utánajárni, hogy az adott tracker megengedi-e.",
        )}
      </p>
      {isOn ? <Badge>{t("Aktív")}</Badge> : <p className="hint">{t("Nincs bekapcsolva.")}</p>}
      {isOn && <TorBoxUploads chosen={uploads} />}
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

function TorBoxUploads({ chosen }: { chosen: string[] }) {
  const trackers = api.useQuery("get", "/web/tracker-names");
  const save = api.useMutation("put", "/web/settings/torbox/uploads");
  return (
    <Loaded query={trackers}>
      {(list) => (
        <fieldset className="options" disabled={save.isPending}>
          <legend>{t("Honnan töltsön fel a TorBoxra?")}</legend>
          {list.map(({ id, name }) => (
            <Check
              key={id}
              label={name}
              checked={chosen.includes(id)}
              onChange={(on) =>
                save.mutate({
                  body: { trackers: on ? [...chosen, id] : chosen.filter((other) => other !== id) },
                })
              }
            />
          ))}
          <Result error={save.error} done={false} />
        </fieldset>
      )}
    </Loaded>
  );
}

function Restart() {
  const restart = api.useMutation("post", "/web/restart", { onSuccess: reloadWhenBack });
  return (
    <Card title={t("Újraindítás")}>
      <p>{t("A beállítások enélkül is életbe lépnek. Akkor lehet rá szükség, ha valami elakadt.")}</p>
      {/* The request only counts as done when the server is back, so the text belongs to the wait. */}
      <Result error={restart.error} done={restart.isPending && t("Újraindul, az oldal magától visszatér…")} />
      <ConfirmButton
        label={t("Szerver újraindítása")}
        confirm={t("Újraindítás")}
        disabled={restart.isPending || restart.isSuccess}
        question={t("A futó lejátszások pár másodpercre megszakadnak. Újraindítod?")}
        onConfirm={() => restart.mutate({})}
      />
    </Card>
  );
}

async function reloadWhenBack() {
  let wasAway = false;
  for (let tries = 0; tries < 120; tries++) {
    await new Promise((resolve) => setTimeout(resolve, 500));
    const isUp = await fetch("/api/health").then(
      (answer) => answer.ok,
      () => false,
    );
    // It may be quicker than we look, so after a while being there is enough.
    if (isUp && (wasAway || tries > 10)) {
      window.location.reload();
      return;
    }
    wasAway ||= !isUp;
  }
}
