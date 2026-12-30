import { type ReactNode, useState } from "react";
import { api, type Schemas } from "../api";
import type { PageProps } from "../app";
import { ago, percent, size } from "../format";
import { t } from "../language";
import { Help } from "../puli";
import {
  Card,
  Check,
  ConfirmButton,
  CopyField,
  Field,
  FoldedCard,
  Form,
  Loaded,
  Page,
  Result,
  Select,
  Submit,
  TextField,
} from "../ui";
import { PreferencesOf } from "./preferences";

type User = Schemas["ListedUser"];

const AGES = [
  { value: "", label: t("Nincs korlát") },
  ...[6, 12, 16, 18].map((age) => ({ value: String(age), label: t("{age} év", { age }) })),
];

export function UsersPage({ user: me }: PageProps) {
  const users = api.useQuery("get", "/web/users");
  const trackers = api.useQuery("get", "/web/trackers");
  const settings = api.useQuery("get", "/web/settings");
  const hasTorBox = settings.data?.has_torbox_key ?? false;
  const configured = (trackers.data ?? []).filter((tracker) => tracker.username !== null);
  return (
    <Page
      title={t("Felhasználók")}
      intro={t("Mindenkinek saját címe, streamlistája és nézési előzménye van. A trackerfiókok közösek.")}
    >
      <Loaded query={users}>
        {(list) =>
          list.map((user) => (
            <UserCard
              key={user.id}
              user={user}
              isMe={user.id === me.id}
              trackers={configured}
              hasTorBox={hasTorBox}
            />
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
  hasTorBox,
}: {
  user: User;
  isMe: boolean;
  trackers: Schemas["TrackerView"][];
  hasTorBox: boolean;
}) {
  const params = { path: { user_id: user.id } };
  const [showsPreferences, setShowsPreferences] = useState(false);
  const { change, set } = useChange(user);
  const remove = api.useMutation("delete", "/web/users/{user_id}");

  return (
    <FoldedCard
      title={isMe ? t("{name} (te)", { name: user.name }) : user.name}
      note={
        user.last_active_at
          ? t("Utoljára aktív: {when}", { when: ago(user.last_active_at) })
          : t("Nincs aktivitás")
      }
    >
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
            onChange={(is_admin) => set({ is_admin })}
          />
          <AgeLimit user={user} />
          <StreamLimit user={user} />
          <StorageLimit user={user} />
          <TrackerAccess user={user} trackers={trackers} />
          {hasTorBox && <TorBoxAccess user={user} />}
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
    </FoldedCard>
  );
}

/** Changes one thing about the user; the rest stays as it is. */
function useChange(user: User) {
  const change = api.useMutation("put", "/web/users/{user_id}");
  const set = (part: Partial<Schemas["UserChange"]>) =>
    change.mutate({ params: { path: { user_id: user.id } }, body: { ...user, ...part } });
  return { change, set };
}

function AgeLimit({ user }: { user: User }) {
  const { change, set } = useChange(user);
  const choose = (value: string) => set({ max_age: (Number(value) || null) as User["max_age"] });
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
        {(field) => <Select {...field} options={AGES} value={String(user.max_age ?? "")} onChange={choose} />}
      </Field>
      <Result error={change.error} done={change.isSuccess && t("Elmentve.")} />
    </>
  );
}

function StreamLimit({ user }: { user: User }) {
  return (
    <NumberLimit
      user={user}
      name="max_streams"
      max={100}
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
    />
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
  return (
    <NumberLimit
      user={user}
      name="max_storage_gb"
      max={1000000}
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
    />
  );
}

/** Empty means that there is no limit. */
function NumberLimit(props: {
  user: User;
  name: "max_streams" | "max_storage_gb";
  max: number;
  label: string;
  hint: string;
  aside: ReactNode;
}) {
  const { user, name, ...field } = props;
  const [limit, setLimit] = useState(String(user[name] ?? ""));
  const { change, set } = useChange(user);
  return (
    <Form onSubmit={() => set({ [name]: limit ? Number(limit) : null })} onChange={() => change.reset()}>
      <TextField
        {...field}
        type="number"
        min={1}
        value={limit}
        onChange={setLimit}
        action={
          <button type="submit" disabled={change.isPending}>
            {t("Beállítás")}
          </button>
        }
      />
      <Result error={change.error} done={change.isSuccess && t("Elmentve.")} />
    </Form>
  );
}

function TrackerAccess({ user, trackers }: { user: User; trackers: Schemas["TrackerView"][] }) {
  const { change, set } = useChange(user);
  const allAllowed = user.allowed_trackers === null;
  const save = (allowed_trackers: string[] | null) => set({ allowed_trackers });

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

/** With no tracker allowed, this decides whether the user gets anything at all. */
function TorBoxAccess({ user }: { user: User }) {
  const { change, set } = useChange(user);
  const onlyTorBox = user.uses_cloud && user.allowed_trackers?.length === 0;
  return (
    <fieldset className="options">
      <div className="label-head">
        <legend>TorBox</legend>
        <Help about={t("Mit kap a felhasználó a TorBoxról?")}>
          <p>
            {t(
              "Bekapcsolva azt is megkapja, ami csak a neki nem engedélyezett trackereken van fent, de csak akkor, ha a TorBoxon már megvan. Ezeket a szerver onnan játssza le: letöltés és seedelés nem indul miattuk.",
            )}
          </p>
          <p>
            {t(
              "Ha egyetlen trackert sem engedélyezel neki, akkor csak a TorBoxon meglévő videókat látja, és semmit sem tölthet le.",
            )}
          </p>
        </Help>
      </div>
      <Check
        label={t("Használhatja a TorBoxot")}
        hint={t("Kikapcsolva minden a neki engedélyezett trackerekről indul.")}
        checked={user.uses_cloud}
        onChange={(uses_cloud) => set({ uses_cloud })}
      />
      {onlyTorBox && (
        <p className="hint">{t("Most csak azt kapja, ami a TorBoxon megvan. Letöltést nem indíthat.")}</p>
      )}
      <Result error={change.error} done={change.isSuccess && t("Elmentve.")} />
    </fieldset>
  );
}

function NewPassword({ user }: { user: User }) {
  const [password, setPassword] = useState("");
  const change = api.useMutation("put", "/web/users/{user_id}/password", {
    onSuccess: () => setPassword(""),
  });

  function submit() {
    change.mutate({ params: { path: { user_id: user.id } }, body: { new: password } });
  }

  return (
    <Form onSubmit={submit}>
      <TextField
        label={t("Új jelszó")}
        hint={t("Legalább 8 karakter.")}
        required
        type="password"
        minLength={8}
        autoComplete="new-password"
        value={password}
        onChange={setPassword}
        action={
          <button type="submit" disabled={change.isPending}>
            {t("Beállítás")}
          </button>
        }
      />
      <Result error={change.error} done={change.isSuccess && t("Az új jelszó elmentve.")} />
    </Form>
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

  function submit() {
    add.mutate({ body: { name, password: password || null, is_admin: false } });
  }

  return (
    <Card title={t("Új felhasználó")}>
      <Form onSubmit={submit}>
        <TextField
          label={t("Felhasználónév")}
          required
          autoComplete="off"
          maxLength={50}
          value={name}
          onChange={setName}
        />
        <TextField
          label={t("Jelszó")}
          hint={t("Üresen hagyhatod, ha csak a lejátszót fogja használni.")}
          type="password"
          minLength={8}
          autoComplete="new-password"
          value={password}
          onChange={setPassword}
        />
        <Submit request={add} done={t("Kész, fent megtalálod a kiegészítője címét.")}>
          {t("Hozzáadás")}
        </Submit>
      </Form>
    </Card>
  );
}
