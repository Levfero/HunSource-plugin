import { type FormEvent, useState } from "react";
import { api } from "../api";
import type { PageProps } from "../app";
import { Card, Field, Page, Result } from "../ui";

export function AccountPage({ user }: PageProps) {
  const [current, setCurrent] = useState("");
  const [password, setPassword] = useState("");
  const change = api.useMutation("put", "/web/users/{user_id}/password", {
    onSuccess: () => {
      setCurrent("");
      setPassword("");
    },
  });

  function submit(event: FormEvent) {
    event.preventDefault();
    change.mutate({ params: { path: { user_id: user.id } }, body: { current, new: password } });
  }

  return (
    <Page title="Fiókom">
      <Card title="Jelszócsere">
        <form onSubmit={submit}>
          <Field label="Jelenlegi jelszó">
            {(field) => (
              <input
                {...field}
                required
                type="password"
                autoComplete="current-password"
                value={current}
                onChange={(event) => setCurrent(event.target.value)}
              />
            )}
          </Field>
          <Field label="Új jelszó" hint="Legalább 8 karakter. A többi böngészőben újra be kell lépned.">
            {(field) => (
              <input
                {...field}
                required
                type="password"
                minLength={8}
                autoComplete="new-password"
                value={password}
                onChange={(event) => setPassword(event.target.value)}
              />
            )}
          </Field>
          <Result error={change.error} done={change.isSuccess && "Az új jelszó elmentve."} />
          <button type="submit" className="primary" disabled={change.isPending}>
            Mentés
          </button>
        </form>
      </Card>
    </Page>
  );
}
