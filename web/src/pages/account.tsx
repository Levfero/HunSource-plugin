import { type SubmitEvent, useState } from "react";
import { api } from "../api";
import type { PageProps } from "../app";
import { t } from "../language";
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

  function submit(event: SubmitEvent) {
    event.preventDefault();
    change.mutate({ params: { path: { user_id: user.id } }, body: { current, new: password } });
  }

  return (
    <Page title={t("Fiókom")}>
      <Card title={t("Jelszócsere")}>
        <form onSubmit={submit}>
          <Field label={t("Jelenlegi jelszó")}>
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
          <Field
            label={t("Új jelszó")}
            hint={t("Legalább 8 karakter. A többi böngészőben újra be kell lépned.")}
          >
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
          <Result error={change.error} done={change.isSuccess && t("Az új jelszó elmentve.")} />
          <button type="submit" className="primary" disabled={change.isPending}>
            {t("Mentés")}
          </button>
        </form>
      </Card>
    </Page>
  );
}
