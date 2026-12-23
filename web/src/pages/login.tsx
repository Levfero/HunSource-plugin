import { useState } from "react";
import { api } from "../api";
import { t } from "../language";
import { Puli } from "../puli";
import { Card, Form, LanguageChoice, Submit, TextField } from "../ui";

export function LoginPage({ isSetup }: { isSetup: boolean }) {
  const [name, setName] = useState("");
  const [password, setPassword] = useState("");
  const logIn = api.useMutation("post", "/web/session");
  const setUp = api.useMutation("post", "/web/session/setup");
  const request = isSetup ? setUp : logIn;

  function submit() {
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
        <Form onSubmit={submit}>
          <TextField
            label={t("Felhasználónév")}
            required
            autoComplete="username"
            value={name}
            onChange={setName}
          />
          <TextField
            label={t("Jelszó")}
            hint={isSetup ? t("Legalább 8 karakter.") : undefined}
            required
            type="password"
            minLength={isSetup ? 8 : undefined}
            autoComplete={isSetup ? "new-password" : "current-password"}
            value={password}
            onChange={setPassword}
          />
          <Submit request={request}>{isSetup ? t("Létrehozás") : t("Belépés")}</Submit>
        </Form>
      </Card>
      <div className="row">
        <LanguageChoice />
      </div>
    </main>
  );
}
