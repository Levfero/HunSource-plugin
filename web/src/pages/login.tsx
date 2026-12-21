import { type SubmitEvent, useState } from "react";
import { api } from "../api";
import { t } from "../language";
import { Puli } from "../puli";
import { Card, Field, LanguageChoice, Result } from "../ui";

export function LoginPage({ isSetup }: { isSetup: boolean }) {
  const [name, setName] = useState("");
  const [password, setPassword] = useState("");
  const logIn = api.useMutation("post", "/web/session");
  const setUp = api.useMutation("post", "/web/session/setup");
  const request = isSetup ? setUp : logIn;

  function submit(event: SubmitEvent) {
    event.preventDefault();
    request.mutate({ body: { name, password } });
  }

  return (
    <main className="login">
      <Puli mood="welcome" />
      <img src={`${import.meta.env.BASE_URL}logo.svg`} alt="HunSource" className="logo" />
      <Card title={isSetup ? t("Üdv a HunSource-ban!") : t("Bejelentkezés")}>
        {isSetup && (
          <p>
            {t(
              "Hozd létre a rendszergazda fiókját. Ha már van felhasználód, az ő nevét add meg: a lejátszóba felvett kiegészítő ugyanúgy működik tovább.",
            )}
          </p>
        )}
        <form onSubmit={submit}>
          <Field label={t("Felhasználónév")}>
            {(field) => (
              <input
                {...field}
                required
                autoComplete="username"
                value={name}
                onChange={(event) => setName(event.target.value)}
              />
            )}
          </Field>
          <Field label={t("Jelszó")} hint={isSetup ? t("Legalább 8 karakter.") : undefined}>
            {(field) => (
              <input
                {...field}
                required
                type="password"
                minLength={isSetup ? 8 : undefined}
                autoComplete={isSetup ? "new-password" : "current-password"}
                value={password}
                onChange={(event) => setPassword(event.target.value)}
              />
            )}
          </Field>
          <Result error={request.error} />
          <button type="submit" className="primary" disabled={request.isPending}>
            {isSetup ? t("Létrehozás") : t("Belépés")}
          </button>
        </form>
      </Card>
      <div className="row">
        <LanguageChoice />
      </div>
    </main>
  );
}
