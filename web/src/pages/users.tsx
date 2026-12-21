import { type SubmitEvent, useState } from "react";
import { api, type Schemas } from "../api";
import type { PageProps, User } from "../app";
import { percent, size } from "../format";
import { t } from "../language";
import { Help } from "../puli";
import { Card, Check, ConfirmButton, CopyField, Field, Loaded, Page, Result, Select } from "../ui";
import { PreferencesOf } from "./preferences";

const AGES = [
  { value: "", label: t("Nincs korlát") },
  ...[6, 12, 16, 18].map((age) => ({ value: String(age), label: t("{age} év", { age }) })),
];

export function UsersPage({ user: me }: PageProps) {
  const users = api.useQuery("get", "/web/users");
  const trackers = api.useQuery("get", "/web/trackers");
  const configured = (trackers.data ?? []).filter((tracker) => tracker.username !== null);
  return (
    <Page
      title={t("Felhasználók")}
      intro={t("Mindenkinek saját címe, streamlistája és nézési előzménye van. A trackerfiókok közösek.")}
    >
      <Loaded query={users}>
        {(list) =>
          list.map((user) => (
            <UserCard key={user.id} user={user} isMe={user.id === me.id} trackers={configured} />
          ))
        }
      </Loaded>
      <NewUser />
    </Page>
  );
}

function UserCard({
  user,
  isMe,
  trackers,
}: {
  user: User;
  isMe: boolean;
  trackers: Schemas["TrackerView"][];
}) {
  const params = { path: { user_id: user.id } };
  const [showsPreferences, setShowsPreferences] = useState(false);
  const change = api.useMutation("put", "/web/users/{user_id}");
  const remove = api.useMutation("delete", "/web/users/{user_id}");

  return (
    <Card title={isMe ? t("{name} (te)", { name: user.name }) : user.name}>
      {!user.can_log_in && (
        <p className="hint">{t("Nincs jelszava: csak a lejátszót használhatja, ide nem léphet be.")}</p>
      )}
      <StorageUsage used={user.used_storage_bytes} limitGb={user.max_storage_gb} />
      <CopyField label={t("A kiegészítő címe")} value={user.addon_url} />
      {!isMe && (
        <>
          <Check
            label={t("Rendszergazda")}
            checked={user.is_admin}
            onChange={(is_admin) => change.mutate({ params, body: { ...user, is_admin } })}
          />
          <AgeLimit user={user} />
          <StreamLimit user={user} />
          <StorageLimit user={user} />
          <TrackerAccess user={user} trackers={trackers} />
          <Result error={change.error} />
          <NewPassword user={user} />
          <details onToggle={(event) => setShowsPreferences(event.currentTarget.open)}>
            <summary>{t("A streamlistája beállításai")}</summary>
            {showsPreferences && <PreferencesOf userId={user.id} />}
          </details>
          <ConfirmButton
            label={t("Törlés")}
            confirm={t("Törlés")}
            disabled={remove.isPending}
            question={t("Törlöd ezt a felhasználót: {name}? A lejátszójában megszűnik a HunSource.", {
              name: user.name,
            })}
            onConfirm={() => remove.mutate({ params })}
          />
          <Result error={remove.error} />
        </>
      )}
    </Card>
  );
}

function AgeLimit({ user }: { user: User }) {
  const change = api.useMutation("put", "/web/users/{user_id}");

  function set(value: string) {
    const max_age = (Number(value) || null) as User["max_age"];
    change.mutate({ params: { path: { user_id: user.id } }, body: { ...user, max_age } });
  }

  return (
    <>
      <Field
        label={t("Korhatár")}
        hint={t(
          "Csak olyan filmet és sorozatot ad, amely ennyi idős nézőnek is való. Amiről ez nem tudható, azt sem.",
        )}
        aside={
          <Help about={t("Mit tud a korhatár?")}>
            <p>
              {t(
                "A magyar besorolást veszi a TMDb-ről. Ha az nincs, akkor a németet, a hollandot, a franciát, a britet vagy az amerikait, ebben a sorrendben.",
              )}
            </p>
            <p>
              {t(
                "A lejátszó a korhatáros filmek adatlapját is megmutathatja, de lejátszható találatot nem kap hozzájuk. A trackereken név szerint keresni ilyenkor nem lehet, mert egy torrent nevéből nem derül ki, kinek való.",
              )}
            </p>
            <p>
              {t(
                "A felhasználó ezt nem tudja átállítani. Amit korábban már elindított, azt a lejátszója a megjegyzett linkkel még folytathatja.",
              )}
            </p>
          </Help>
        }
      >
        {(field) => <Select {...field} options={AGES} value={String(user.max_age ?? "")} onChange={set} />}
      </Field>
      <Result error={change.error} done={change.isSuccess && t("Elmentve.")} />
    </>
  );
}

function StreamLimit({ user }: { user: User }) {
  const [limit, setLimit] = useState(String(user.max_streams ?? ""));
  const change = api.useMutation("put", "/web/users/{user_id}");

  function submit(event: SubmitEvent) {
    event.preventDefault();
    change.mutate({
      params: { path: { user_id: user.id } },
      body: { ...user, max_streams: limit ? Number(limit) : null },
    });
  }

  return (
    <form onSubmit={submit} onChange={() => change.reset()}>
      <Field
        label={t("Egyszerre legfeljebb ennyi lejátszás")}
        hint={t("Üresen nincs korlát.")}
        aside={
          <Help about={t("Mire jó a lejátszási korlát?")}>
            <p>
              {t(
                "Korlátozza, hogy a felhasználó egyszerre hány külön filmet vagy epizódot tud elindítani. Ugyanannak a fájlnak a tekerése vagy újrapufferelése nem számít külön lejátszásnak.",
              )}
            </p>
          </Help>
        }
      >
        {(field) => (
          <div className="row">
            <input
              {...field}
              type="number"
              min={1}
              max={100}
              value={limit}
              onChange={(event) => setLimit(event.target.value)}
            />
            <button type="submit" disabled={change.isPending}>
              {t("Beállítás")}
            </button>
          </div>
        )}
      </Field>
      <Result error={change.error} done={change.isSuccess && t("Elmentve.")} />
    </form>
  );
}

export function StorageUsage({ used, limitGb }: { used: number; limitGb: number | null }) {
  const limitBytes = limitGb ? limitGb * 1024 ** 3 : null;
  return (
    <div>
      <p className="hint">
        {limitBytes
          ? t("Foglalt tárhely: {used} / {limit} GiB ({percent})", {
              used: size(used),
              limit: limitGb ?? 0,
              percent: percent(Math.min(used, limitBytes), limitBytes),
            })
          : t("Foglalt tárhely: {used}", { used: size(used) })}
      </p>
      {limitBytes && (
        <progress max={limitBytes} value={Math.min(used, limitBytes)} aria-label={t("Foglalt tárhely")} />
      )}
    </div>
  );
}

function StorageLimit({ user }: { user: User }) {
  const [limit, setLimit] = useState(String(user.max_storage_gb ?? ""));
  const change = api.useMutation("put", "/web/users/{user_id}");

  function submit(event: SubmitEvent) {
    event.preventDefault();
    change.mutate({
      params: { path: { user_id: user.id } },
      body: { ...user, max_storage_gb: limit ? Number(limit) : null },
    });
  }

  return (
    <form onSubmit={submit} onChange={() => change.reset()}>
      <Field
        label={t("Tárhelykeret (GiB)")}
        hint={t(
          "Üresen nincs korlát. Teljes letöltésű trackernél az egész torrent, egyébként a letöltött rész számít bele.",
        )}
        aside={
          <Help about={t("Hogyan számolódik a tárhelykeret?")}>
            <p>
              {t(
                "Ha a felhasználó új letöltést indít, annak mérete hozzáadódik a foglalt tárhelyéhez: teljes letöltésű trackernél az egész torrent, egyébként csak a lemezre került rész.",
              )}
            </p>
            <p>
              {t(
                "Ami már le van töltve a szerveren, azt keret nélkül is elindíthatja. Ha a napi vagy kézi takarítás töröl egy torrentet, a felszabaduló hely azonnal visszakerül a keretébe.",
              )}
            </p>
          </Help>
        }
      >
        {(field) => (
          <div className="row">
            <input
              {...field}
              type="number"
              min={1}
              max={1000000}
              value={limit}
              onChange={(event) => setLimit(event.target.value)}
            />
            <button type="submit" disabled={change.isPending}>
              {t("Beállítás")}
            </button>
          </div>
        )}
      </Field>
      <Result error={change.error} done={change.isSuccess && t("Elmentve.")} />
    </form>
  );
}

function TrackerAccess({ user, trackers }: { user: User; trackers: Schemas["TrackerView"][] }) {
  const change = api.useMutation("put", "/web/users/{user_id}");
  const allAllowed = user.allowed_trackers === null;

  function save(allowed_trackers: string[] | null) {
    change.mutate({ params: { path: { user_id: user.id } }, body: { ...user, allowed_trackers } });
  }

  function toggleOne(trackerId: string, checked: boolean) {
    const current = user.allowed_trackers ?? trackers.map((tracker) => tracker.id);
    const next = checked ? [...current, trackerId] : current.filter((existing) => existing !== trackerId);
    save(next);
  }

  return (
    <fieldset className="options">
      <div className="label-head">
        <legend>{t("Engedélyezett trackerek")}</legend>
        <Help about={t("Mire jó a tracker-korlátozás?")}>
          <p>
            {t(
              "Alapból minden felhasználó az összes beállított trackerről kap találatokat. Ha kikapcsolod, kiválaszthatod, mely trackerekről kereshet és indíthat lejátszást.",
            )}
          </p>
          <p>
            {t(
              "Hasznos például, ha egy családtagnak csak a részleges letöltést támogató trackereket engeded, a szigorúbb vagy teljes letöltést kérő oldalakat pedig elrejted előle.",
            )}
          </p>
        </Help>
      </div>
      <Check
        label={t("Minden beállított tracker")}
        hint={t("Kikapcsolva megadhatod, mely trackerekről kereshet és tölthet le.")}
        checked={allAllowed}
        onChange={(checked) => save(checked ? null : trackers.map((tracker) => tracker.id))}
      />
      {!allAllowed &&
        (trackers.length === 0 ? (
          <p className="hint">{t("Nincs beállított tracker.")}</p>
        ) : (
          trackers.map((tracker) => (
            <Check
              key={tracker.id}
              label={tracker.name}
              checked={user.allowed_trackers?.includes(tracker.id) ?? false}
              onChange={(checked) => toggleOne(tracker.id, checked)}
            />
          ))
        ))}
      <Result error={change.error} done={change.isSuccess && t("Elmentve.")} />
    </fieldset>
  );
}

function NewPassword({ user }: { user: User }) {
  const [password, setPassword] = useState("");
  const change = api.useMutation("put", "/web/users/{user_id}/password", {
    onSuccess: () => setPassword(""),
  });

  function submit(event: SubmitEvent) {
    event.preventDefault();
    change.mutate({ params: { path: { user_id: user.id } }, body: { new: password } });
  }

  return (
    <form onSubmit={submit}>
      <Field label={t("Új jelszó")} hint={t("Legalább 8 karakter.")}>
        {(field) => (
          <div className="row">
            <input
              {...field}
              required
              type="password"
              minLength={8}
              autoComplete="new-password"
              value={password}
              onChange={(event) => setPassword(event.target.value)}
            />
            <button type="submit" disabled={change.isPending}>
              {t("Beállítás")}
            </button>
          </div>
        )}
      </Field>
      <Result error={change.error} done={change.isSuccess && t("Az új jelszó elmentve.")} />
    </form>
  );
}

function NewUser() {
  const [name, setName] = useState("");
  const [password, setPassword] = useState("");
  const add = api.useMutation("post", "/web/users", {
    onSuccess: () => {
      setName("");
      setPassword("");
    },
  });

  function submit(event: SubmitEvent) {
    event.preventDefault();
    add.mutate({ body: { name, password: password || null, is_admin: false } });
  }

  return (
    <Card title={t("Új felhasználó")}>
      <form onSubmit={submit}>
        <Field label={t("Felhasználónév")}>
          {(field) => (
            <input
              {...field}
              required
              autoComplete="off"
              maxLength={50}
              value={name}
              onChange={(event) => setName(event.target.value)}
            />
          )}
        </Field>
        <Field label={t("Jelszó")} hint={t("Üresen hagyhatod, ha csak a lejátszót fogja használni.")}>
          {(field) => (
            <input
              {...field}
              type="password"
              minLength={8}
              autoComplete="new-password"
              value={password}
              onChange={(event) => setPassword(event.target.value)}
            />
          )}
        </Field>
        <Result error={add.error} done={add.isSuccess && t("Kész, fent megtalálod a kiegészítője címét.")} />
        <button type="submit" className="primary" disabled={add.isPending}>
          {t("Hozzáadás")}
        </button>
      </form>
    </Card>
  );
}
