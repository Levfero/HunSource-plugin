import { type FormEvent, useState } from "react";
import { api } from "../api";
import { Card, Field, Result } from "../ui";

export function LoginPage({ isSetup }: { isSetup: boolean }) {
  const [name, setName] = useState("");
  const [password, setPassword] = useState("");
  const logIn = api.useMutation("post", "/web/session");
  const setUp = api.useMutation("post", "/web/session/setup");
  const request = isSetup ? setUp : logIn;

  function submit(event: FormEvent) {
    event.preventDefault();
    request.mutate({ body: { name, password } });
  }

  return (
    <main className="login">
      <img src="/logo.svg" alt="HunSource" />
      <Card title={isSetup ? "Üdv a HunSource-ban!" : "Bejelentkezés"}>
        {isSetup && (
          <p>
            Hozd létre a rendszergazda fiókját. Ha már van felhasználód, az ő nevét add meg: a lejátszóba
            felvett kiegészítő ugyanúgy működik tovább.
          </p>
        )}
        <form onSubmit={submit}>
          <Field label="Felhasználónév">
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
          <Field label="Jelszó" hint={isSetup ? "Legalább 8 karakter." : undefined}>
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
            {isSetup ? "Létrehozás" : "Belépés"}
          </button>
        </form>
      </Card>
    </main>
  );
}
