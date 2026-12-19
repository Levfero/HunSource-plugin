import { type FormEvent, useState } from "react";
import { api } from "../api";
import type { PageProps, User } from "../app";
import { Card, Check, ConfirmButton, CopyField, Field, Loaded, Page, Result } from "../ui";
import { PreferencesOf } from "./preferences";

export function UsersPage({ user: me }: PageProps) {
  const users = api.useQuery("get", "/web/users");
  return (
    <Page
      title="Felhasználók"
      intro="Mindenkinek saját címe, streamlistája és nézési előzménye van. A trackerfiókok közösek."
    >
      <Loaded query={users}>
        {(list) => list.map((user) => <UserCard key={user.id} user={user} isMe={user.id === me.id} />)}
      </Loaded>
      <NewUser />
    </Page>
  );
}

function UserCard({ user, isMe }: { user: User; isMe: boolean }) {
  const params = { path: { user_id: user.id } };
  const [showsPreferences, setShowsPreferences] = useState(false);
  const change = api.useMutation("put", "/web/users/{user_id}");
  const remove = api.useMutation("delete", "/web/users/{user_id}");

  return (
    <Card title={isMe ? `${user.name} (te)` : user.name}>
      {!user.can_log_in && (
        <p className="hint">Nincs jelszava: csak a lejátszót használhatja, ide nem léphet be.</p>
      )}
      <CopyField label="A kiegészítő címe" value={user.addon_url} />
      {!isMe && (
        <>
          <Check
            label="Rendszergazda"
            checked={user.is_admin}
            onChange={(is_admin) => change.mutate({ params, body: { ...user, is_admin } })}
          />
          <StreamLimit user={user} />
          <Result error={change.error} />
          <NewPassword user={user} />
          <details onToggle={(event) => setShowsPreferences(event.currentTarget.open)}>
            <summary>A streamlistája beállításai</summary>
            {showsPreferences && <PreferencesOf userId={user.id} />}
          </details>
          <ConfirmButton
            label="Törlés"
            confirm="Törlés"
            disabled={remove.isPending}
            question={`Törlöd ezt a felhasználót: ${user.name}? A lejátszójában megszűnik a HunSource.`}
            onConfirm={() => remove.mutate({ params })}
          />
          <Result error={remove.error} />
        </>
      )}
    </Card>
  );
}

function StreamLimit({ user }: { user: User }) {
  const [limit, setLimit] = useState(String(user.max_streams ?? ""));
  const change = api.useMutation("put", "/web/users/{user_id}");

  function submit(event: FormEvent) {
    event.preventDefault();
    change.mutate({
      params: { path: { user_id: user.id } },
      body: { ...user, max_streams: limit ? Number(limit) : null },
    });
  }

  return (
    <form onSubmit={submit} onChange={() => change.reset()}>
      <Field label="Egyszerre legfeljebb ennyi lejátszás" hint="Üresen nincs korlát.">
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
              Beállítás
            </button>
          </div>
        )}
      </Field>
      <Result error={change.error} done={change.isSuccess && "Elmentve."} />
    </form>
  );
}

function NewPassword({ user }: { user: User }) {
  const [password, setPassword] = useState("");
  const change = api.useMutation("put", "/web/users/{user_id}/password", {
    onSuccess: () => setPassword(""),
  });

  function submit(event: FormEvent) {
    event.preventDefault();
    change.mutate({ params: { path: { user_id: user.id } }, body: { new: password } });
  }

  return (
    <form onSubmit={submit}>
      <Field label="Új jelszó" hint="Legalább 8 karakter.">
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
              Beállítás
            </button>
          </div>
        )}
      </Field>
      <Result error={change.error} done={change.isSuccess && "Az új jelszó elmentve."} />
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

  function submit(event: FormEvent) {
    event.preventDefault();
    add.mutate({ body: { name, password: password || null, is_admin: false } });
  }

  return (
    <Card title="Új felhasználó">
      <form onSubmit={submit}>
        <Field label="Felhasználónév">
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
        <Field label="Jelszó" hint="Üresen hagyhatod, ha csak a lejátszót fogja használni.">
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
        <Result error={add.error} done={add.isSuccess && "Kész, fent megtalálod a kiegészítője címét."} />
        <button type="submit" className="primary" disabled={add.isPending}>
          Hozzáadás
        </button>
      </form>
    </Card>
  );
}
