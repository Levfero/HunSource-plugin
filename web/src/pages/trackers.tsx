import { type FormEvent, useState } from "react";
import { api, type Schemas } from "../api";
import { Card, ConfirmButton, Field, Loaded, Page, Result } from "../ui";

type Tracker = Schemas["TrackerState"];

export function TrackersPage() {
  const trackers = api.useQuery("get", "/web/trackers");
  return (
    <Page
      title="Trackerek"
      intro="Ezeken keres a HunSource, a te fiókjaiddal. A jelszavak csak a szervereden tárolódnak."
    >
      <Loaded query={trackers}>
        {(list) =>
          // The ones in use come first; otherwise the order stays alphabetical.
          [...list.filter((tracker) => tracker.username), ...list.filter((tracker) => !tracker.username)].map(
            (tracker) => <TrackerCard key={tracker.id} tracker={tracker} />,
          )
        }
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
          {tracker.name}
        </>
      }
    >
      <p className="hint">{tracker.username ? `Fiók: ${tracker.username}` : "Nincs beállítva."}</p>
      {tracker.problem && <p className="error">{tracker.problem}</p>}
      {isOpen ? (
        <TrackerForm tracker={tracker} onClose={() => setOpen(false)} />
      ) : (
        <div className="row wrap">
          <button type="button" onClick={() => setOpen(true)}>
            {tracker.username ? "Fiók módosítása" : "Fiók megadása"}
          </button>
          {tracker.username && (
            <ConfirmButton
              label="Eltávolítás"
              confirm="Eltávolítás"
              disabled={remove.isPending}
              question={`Többet nem keres itt: ${tracker.name}. A letöltött torrentek megmaradnak és tovább seedelnek, de maguktól már nem törlődnek.`}
              onConfirm={() => remove.mutate({ params: { path: { tracker_id: tracker.id } } })}
            />
          )}
        </div>
      )}
      <Result error={remove.error} />
    </Card>
  );
}

function TrackerForm({ tracker, onClose }: { tracker: Tracker; onClose: () => void }) {
  const [username, setUsername] = useState(tracker.username ?? "");
  const [password, setPassword] = useState("");
  const [secret, setSecret] = useState("");
  const save = api.useMutation("put", "/web/trackers/{tracker_id}", { onSuccess: onClose });

  function submit(event: FormEvent) {
    event.preventDefault();
    save.mutate({
      params: { path: { tracker_id: tracker.id } },
      body: { username, password, totp_secret: secret || null },
    });
  }

  return (
    <form onSubmit={submit} autoComplete="off">
      <Field label="Felhasználónév">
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
      <Field label="Jelszó">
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
      {tracker.has_two_factor && (
        <Field
          label="A kétlépcsős azonosítás titkos kulcsa"
          hint="Csak akkor kell, ha be van kapcsolva. Nem a hatjegyű kód, hanem a bekapcsoláskor kapott hosszú kulcs."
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
          {save.isPending ? "Belépés…" : "Belépés és mentés"}
        </button>
        <button type="button" onClick={onClose}>
          Mégse
        </button>
      </div>
    </form>
  );
}
