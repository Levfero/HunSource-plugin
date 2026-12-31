import { useState } from "react";
import { api, type Schemas } from "../api";
import { Icon } from "../icons";
import { rich, t } from "../language";
import { Help } from "../puli";
import {
  Card,
  Check,
  ConfirmButton,
  Elsewhere,
  Field,
  Form,
  Loaded,
  Page,
  Result,
  Select,
  TextField,
} from "../ui";

type Tracker = Schemas["TrackerView"];

export function TrackersPage() {
  const trackers = api.useQuery("get", "/web/trackers");
  return (
    <Page
      isWide
      title={t("Trackerek")}
      intro={t("Ezeken keres a HunSource, a te fiókjaiddal. A jelszavak csak a szervereden tárolódnak.")}
    >
      <Loaded query={trackers}>
        {(list) => (
          <>
            <NewTracker trackers={list.filter((tracker) => !tracker.username)} />
            <div className="columns">
              {list
                .filter((tracker) => tracker.username)
                .map((tracker) => (
                  <TrackerCard key={tracker.id} tracker={tracker} />
                ))}
            </div>
          </>
        )}
      </Loaded>
    </Page>
  );
}

/** The ones without an account only take up a line of a list, until one of them is chosen. */
function NewTracker({ trackers }: { trackers: Tracker[] }) {
  const [id, setId] = useState("");
  const chosen = trackers.find((tracker) => tracker.id === id);
  if (trackers.length === 0) {
    return null;
  }
  return (
    <Card title={t("Új tracker")}>
      <Field label={t("Melyik trackeren van fiókod?")}>
        {(field) => (
          <Select
            {...field}
            options={[
              { value: "", label: t("Válassz a listából…") },
              ...trackers.map((tracker) => ({ value: tracker.id, label: tracker.name })),
            ]}
            value={chosen?.id ?? ""}
            onChange={setId}
          />
        )}
      </Field>
      {chosen && (
        <>
          <SiteLink tracker={chosen} />
          <TrackerForm key={chosen.id} tracker={chosen} onClose={() => setId("")} />
        </>
      )}
    </Card>
  );
}

function SiteLink({ tracker }: { tracker: Tracker }) {
  return (
    <Elsewhere href={tracker.site} className="tracker-link">
      {tracker.name}
      <Icon name="external" size={14} />
    </Elsewhere>
  );
}

function TrackerCard({ tracker }: { tracker: Tracker }) {
  const [isOpen, setOpen] = useState(false);
  const remove = api.useMutation("delete", "/web/trackers/{tracker_id}");
  return (
    <Card
      title={
        <>
          <span className={`dot ${tracker.problem ? "problem" : "works"}`} aria-hidden="true" />
          <SiteLink tracker={tracker} />
        </>
      }
      aside={
        <Help about={t("Mikor kell a teljes torrent?")}>
          <p>
            {t(
              "Nézés közben a szerver csak azt tölti le, amit nézel. Egy évadból így csak az a rész jön le, amelyiket elindítottad.",
            )}
          </p>
          <p>
            {t(
              "Kapcsold be a teljes letöltést, ha a tracker szabályzata ezt kéri, vagy ha az arányodat szeretnéd javítani: aki mindent letöltött, az többet tud feltölteni.",
            )}
          </p>
        </Help>
      }
    >
      <p className="hint">{t("Fiók: {name}", { name: tracker.username ?? "" })}</p>
      {tracker.problem && <p className="error">{tracker.problem}</p>}
      {isOpen ? (
        <TrackerForm tracker={tracker} onClose={() => setOpen(false)} />
      ) : (
        <div className="row wrap">
          <button type="button" onClick={() => setOpen(true)}>
            {t("Fiók módosítása")}
          </button>
          <ConfirmButton
            label={t("Eltávolítás")}
            confirm={t("Eltávolítás")}
            disabled={remove.isPending}
            question={t(
              "Többet nem keres itt: {name}. A letöltött torrentek megmaradnak és tovább seedelnek, de maguktól már nem törlődnek.",
              { name: tracker.name },
            )}
            onConfirm={() => remove.mutate({ params: { path: { tracker_id: tracker.id } } })}
          />
        </div>
      )}
      <Result error={remove.error} />
      <WholeTorrents tracker={tracker} />
      <HitAndRun tracker={tracker} />
    </Card>
  );
}

function WholeTorrents({ tracker }: { tracker: Tracker }) {
  const change = api.useMutation("put", "/web/trackers/{tracker_id}/whole");
  return (
    <>
      <Check
        label={t("Mindig a teljes torrentet töltse le")}
        hint={t(
          "Kikapcsolva csak azt a részt tölti le, amelyet néztek. A meglévő torrentekre a következő megnyitásuktól érvényes.",
        )}
        checked={tracker.whole_torrents}
        onChange={(is_on) => change.mutate({ params: { path: { tracker_id: tracker.id } }, body: { is_on } })}
      />
      {tracker.must_be_whole && !tracker.whole_torrents && (
        <p className="error">{t("Ennek a trackernek a szabályzata a teljes letöltést kéri.")}</p>
      )}
      <Result error={change.error} />
    </>
  );
}

function HitAndRun({ tracker }: { tracker: Tracker }) {
  const change = api.useMutation("put", "/web/trackers/{tracker_id}/owed");
  const heed = (count: boolean) =>
    change.mutate({ params: { path: { tracker_id: tracker.id } }, body: { count } });
  return (
    <>
      {!tracker.heeds_owed && (
        <p className="error">
          {t("A szerver azt is törölheti, amit ennél a trackernél még seedelned kellene.")}
        </p>
      )}
      <details open={!tracker.heeds_owed}>
        <summary>Hit and run</summary>
        <div className="stack">
          <p className="hint">
            {t(
              "Törlés előtt a szerver megnézi a tracker listáján, hogy mit kell még seedelned, és azt megtartja.",
            )}
          </p>
          {tracker.heeds_owed ? (
            <ConfirmButton
              label={t("Figyelés kikapcsolása")}
              confirm={t("Kikapcsolás")}
              disabled={change.isPending}
              question={t(
                "Ezután azt is törölheti, amit még seedelned kellene. Ezért a tracker büntetést adhat, akár a fiókodat is letilthatja. Biztosan kikapcsolod?",
              )}
              onConfirm={() => heed(false)}
            />
          ) : (
            <button type="button" className="primary" disabled={change.isPending} onClick={() => heed(true)}>
              {t("Figyelés bekapcsolása")}
            </button>
          )}
        </div>
      </details>
      <Result error={change.error} />
    </>
  );
}

function TrackerForm({ tracker, onClose }: { tracker: Tracker; onClose: () => void }) {
  const [username, setUsername] = useState(tracker.username ?? "");
  const [password, setPassword] = useState("");
  const [secret, setSecret] = useState("");
  const [cookie, setCookie] = useState(tracker.needs_cookie ? "" : null); // none if it is not wanted
  const save = api.useMutation("put", "/web/trackers/{tracker_id}", { onSuccess: onClose });

  function submit() {
    save.mutate({
      params: { path: { tracker_id: tracker.id } },
      body: { username, password, totp_secret: secret || null, cookie },
    });
  }

  return (
    <Form onSubmit={submit} autoComplete="off">
      <TextField
        label={t("Felhasználónév")}
        required
        autoComplete="off"
        value={username}
        onChange={setUsername}
      />
      {tracker.needs_cookie ? (
        <p className="hint">
          {t(
            "Ennek az oldalnak a belépésénél olyan ellenőrzés van, amelyet csak ember tud teljesíteni. Ezért te lépsz be, és a HunSource a böngésződ sütijét használja.",
          )}
        </p>
      ) : (
        <TextField
          label={t("Jelszó")}
          required
          type="password"
          autoComplete="new-password"
          value={password}
          onChange={setPassword}
        />
      )}
      {tracker.has_two_factor && (
        <TextField
          label={t("A kétlépcsős azonosítás titkos kulcsa")}
          hint={t(
            "Csak akkor kell, ha be van kapcsolva. Nem a hatjegyű kód, hanem a bekapcsoláskor kapott hosszú kulcs.",
          )}
          type="password"
          autoComplete="new-password"
          value={secret}
          onChange={setSecret}
        />
      )}
      {!tracker.needs_cookie && (
        <Check
          label={t("Tartaléknak a böngészőm sütijét is megadom")}
          hint={t("Ha a tracker a jó jelszót sem fogadja el, a HunSource ezzel lép be.")}
          checked={cookie !== null}
          onChange={(isWanted) => setCookie(isWanted ? "" : null)}
        />
      )}
      {cookie !== null && <CookieField site={tracker.site} value={cookie} onChange={setCookie} />}
      <Result error={save.error} />
      <div className="row">
        <button type="submit" className="primary" disabled={save.isPending}>
          {save.isPending ? t("Belépés…") : t("Belépés és mentés")}
        </button>
        <button type="button" onClick={onClose}>
          {t("Mégse")}
        </button>
      </div>
    </Form>
  );
}

/** The user logs in to the site in this browser, and the server goes on with that. */
function CookieField(props: { site: string; value: string; onChange: (value: string) => void }) {
  return (
    <>
      <ol className="steps">
        <li>
          {rich("Ebben a böngészőben lépj be ide: {site}", {
            site: <Elsewhere href={props.site}>{new URL(props.site).host}</Elsewhere>,
          })}
        </li>
        <li>{t("Nyomd meg ott az F12-t, válaszd a Network (Hálózat) fület, és frissítsd az oldalt.")}</li>
        <li>
          {t(
            "Kattints a lista legfelső sorára, és a Request Headers (Kérelemfejlécek) résznél másold ki a Cookie sor teljes értékét.",
          )}
        </li>
      </ol>
      <TextField
        label={t("Süti (Cookie)")}
        hint={t(
          "Ugyanolyan titok, mint a jelszó. Ha kilépsz az oldalról a böngészőben, ez is érvényét veszti.",
        )}
        required
        type="password"
        autoComplete="off"
        value={props.value}
        onChange={props.onChange}
      />
    </>
  );
}
