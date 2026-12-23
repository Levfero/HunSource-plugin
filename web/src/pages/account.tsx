import { useState } from "react";
import { api } from "../api";
import type { PageProps } from "../app";
import { t } from "../language";
import { Card, Form, Page, Submit, TextField } from "../ui";

export function AccountPage({ user }: PageProps) {
  const [current, setCurrent] = useState("");
  const [password, setPassword] = useState("");
  const change = api.useMutation("put", "/web/users/{user_id}/password", {
    onSuccess: () => {
      setCurrent("");
      setPassword("");
    },
  });

  function submit() {
    change.mutate({ params: { path: { user_id: user.id } }, body: { current, new: password } });
  }

  return (
    <Page title={t("Fiókom")}>
      <Card title={t("Jelszócsere")}>
        <Form onSubmit={submit}>
          <TextField
            label={t("Jelenlegi jelszó")}
            required
            type="password"
            autoComplete="current-password"
            value={current}
            onChange={setCurrent}
          />
          <TextField
            label={t("Új jelszó")}
            hint={t("Legalább 8 karakter. A többi böngészőben újra be kell lépned.")}
            required
            type="password"
            minLength={8}
            autoComplete="new-password"
            value={password}
            onChange={setPassword}
          />
          <Submit request={change} done={t("Az új jelszó elmentve.")}>
            {t("Mentés")}
          </Submit>
        </Form>
      </Card>
    </Page>
  );
}
