import { type SubmitEvent, useState } from "react";
import { api, type Schemas } from "../api";
import { Icon } from "../icons";
import { rich, t } from "../language";
import { Help } from "../puli";
import { Card, Check, ConfirmButton, Elsewhere, Field, Loaded, Page, Result } from "../ui";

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
          <div className="columns">
            {/* The ones in use come first; otherwise the order stays alphabetical. */}
            {[
              ...list.filter((tracker) => tracker.username),
              ...list.filter((tracker) => !tracker.username),
            ].map((tracker) => (
              <TrackerCard key={tracker.id} tracker={tracker} />
            ))}
          </div>
        )}
      </Loaded>
    </Page>
  );
}

function TrackerCard({ tracker }: { tracker: Tracker }) {
  const [isOpen, setOpen] = useState(false);
  const remove = api.useMutation("delete", "/web/trackers/{tracker_id}");
  const state = tracker.problem ? "problem" : tracker.username ? "works" : "off";
  return (
    <Card
      title={
        <>
          <span className={`dot ${state}`} aria-hidden="true" />
          <Elsewhere href={tracker.site} className="tracker-link">
            {tracker.name}
            <Icon name="external" size={14} />
          </Elsewhere>
        </>
      }
      aside={
        tracker.username && (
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
        )
      }
    >
      <p className="hint">
        {tracker.username ? t("Fiók: {name}", { name: tracker.username }) : t("Nincs beállítva.")}
      </p>
      {tracker.problem && <p className="error">{tracker.problem}</p>}
      {isOpen ? (
        <TrackerForm tracker={tracker} onClose={() => setOpen(false)} />
      ) : (
        <div className="row wrap">
          <button type="button" onClick={() => setOpen(true)}>
            {tracker.username ? t("Fiók módosítása") : t("Fiók megadása")}
          </button>
          {tracker.username && (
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
          )}
        </div>
      )}
      <Result error={remove.error} />
      {tracker.username && <WholeTorrents tracker={tracker} />}
      {tracker.username && <HitAndRun tracker={tracker} />}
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
  const [cookie, setCookie] = useState("");
  const save = api.useMutation("put", "/web/trackers/{tracker_id}", { onSuccess: onClose });

  function submit(event: SubmitEvent) {
    event.preventDefault();
    save.mutate({
      params: { path: { tracker_id: tracker.id } },
      body: { username, password, totp_secret: secret || null, cookie: cookie || null },
    });
  }

  return (
    <form onSubmit={submit} autoComplete="off">
      <Field label={t("Felhasználónév")}>
        {(field) => (
          <input
            {...field}
            required
            autoComplete="off"
            value={username}
            onChange={(event) => setUsername(event.target.value)}
          />
        )}
      </Field>
      {tracker.needs_cookie ? (
        <CookieField site={tracker.site} value={cookie} onChange={setCookie} />
      ) : (
        <Field label={t("Jelszó")}>
          {(field) => (
            <input
              {...field}
              required
              type="password"
              autoComplete="new-password"
              value={password}
              onChange={(event) => setPassword(event.target.value)}
            />
          )}
        </Field>
      )}
      {tracker.has_two_factor && (
        <Field
          label={t("A kétlépcsős azonosítás titkos kulcsa")}
          hint={t(
            "Csak akkor kell, ha be van kapcsolva. Nem a hatjegyű kód, hanem a bekapcsoláskor kapott hosszú kulcs.",
          )}
        >
          {(field) => (
            <input
              {...field}
              type="password"
              autoComplete="new-password"
              value={secret}
              onChange={(event) => setSecret(event.target.value)}
            />
          )}
        </Field>
      )}
      <Result error={save.error} />
      <div className="row">
        <button type="submit" className="primary" disabled={save.isPending}>
          {save.isPending ? t("Belépés…") : t("Belépés és mentés")}
        </button>
        <button type="button" onClick={onClose}>
          {t("Mégse")}
        </button>
      </div>
    </form>
  );
}

/** For a site where only a person can log in: it is done in this browser, and the server goes on with that. */
function CookieField(props: { site: string; value: string; onChange: (value: string) => void }) {
  return (
    <>
      <p className="hint">
        {t(
          "Ennek az oldalnak a belépésénél olyan ellenőrzés van, amelyet csak ember tud teljesíteni. Ezért te lépsz be, és a HunSource a böngésződ sütijét használja.",
        )}
      </p>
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
      <Field
        label={t("Süti (Cookie)")}
        hint={t(
          "Ugyanolyan titok, mint a jelszó. Ha kilépsz az oldalról a böngészőben, ez is érvényét veszti.",
        )}
      >
        {(field) => (
          <input
            {...field}
            required
            type="password"
            autoComplete="off"
            value={props.value}
            onChange={(event) => props.onChange(event.target.value)}
          />
        )}
      </Field>
    </>
  );
}
