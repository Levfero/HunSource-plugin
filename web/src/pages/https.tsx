import { type FormEvent, useState } from "react";
import { api } from "../api";
import { Badge, Card, Check, ConfirmButton, Field, Loaded, Result } from "../ui";

/** A part of the page about the server. */
export function HttpsCard() {
  const https = api.useQuery("get", "/web/https", undefined, {
    refetchInterval: (query) => (query.state.data?.is_waiting ? 3000 : false),
  });
  const choose = api.useMutation("put", "/web/https");
  return (
    <Card title="Titkosított kapcsolat (HTTPS)">
      <p>
        Egyes lejátszók és böngészők csak így fogadják el a kiegészítőt. A mostani címed mellette ugyanúgy
        működik tovább.
      </p>
      <Loaded query={https}>
        {({ source, port, problem, is_waiting, address }) => (
          <>
            {is_waiting && (
              <p role="status">
                A tanúsítvány igénylése folyamatban. Ez néhány percig tart, addig elnavigálhatsz.
              </p>
            )}
            {source !== "off" && !problem && !is_waiting && <Badge>Aktív</Badge>}
            {problem && <p className="error">{problem}</p>}
            {source === "off" && (
              <button
                type="button"
                className="primary"
                disabled={choose.isPending}
                onClick={() => choose.mutate({ body: { source: "local" } })}
              >
                {choose.isPending ? "Bekapcsolás…" : "Bekapcsolás az otthoni hálózaton"}
              </button>
            )}
            {source === "local" &&
              (address ? (
                <p>
                  Nyisd meg ezt a címet, és a <em>Lejátszó</em> oldalon onnan másold ki a kiegészítő címét:
                  <br />
                  <a href={address}>{address}</a>
                </p>
              ) : (
                <p>
                  A címéhez nyisd meg ezt az oldalt a szerver helyi IP-címén, például:{" "}
                  <code>http://192.168.1.10:7070</code>
                </p>
              ))}
            {source === "name" && address && !is_waiting && (
              <p>
                A szerver ezen a néven érhető el. Nyisd meg, és a <em>Lejátszó</em> oldalon onnan másold ki a
                kiegészítő címét:
                <br />
                <a href={address}>{address}</a>
              </p>
            )}
            {source === "own" && (
              <p>
                A saját tanúsítványoddal működik, a {port}-es porton: azon a néven nyisd meg, amelyre
                kiállították.
              </p>
            )}
            {source !== "off" && (
              <ConfirmButton
                label="Kikapcsolás"
                confirm="Kikapcsolás"
                disabled={choose.isPending}
                question="A https-sel kezdődő címek nem fognak működni. A lejátszókban, ahol ilyet adtál meg, újra fel kell venned a kiegészítőt."
                onConfirm={() => choose.mutate({ body: { source: "off" } })}
              />
            )}
            <Result error={choose.error} />
          </>
        )}
      </Loaded>
      <p className="hint">
        Az otthoni hálózathoz egy ingyenes, nyilvános tanúsítványt használ (local-ip.medicmobile.org). Ez a
        kompatibilitáshoz kell, a kulcsát bárki ismerheti, ezért az internet felé ne ezt használd.
      </p>
      <FreeName />
      <OwnCertificate />
    </Card>
  );
}

const IP_ADDRESS = /^(?!127\.)\d+\.\d+\.\d+\.\d+$/;

function FreeName() {
  const here = window.location.hostname;
  const [host, setHost] = useState("");
  const [token, setToken] = useState("");
  const [isAtHome, setAtHome] = useState(true);
  const [ip, setIp] = useState(IP_ADDRESS.test(here) ? here : "");
  const save = api.useMutation("put", "/web/https/name", { onSuccess: () => setToken("") });

  function submit(event: FormEvent) {
    event.preventDefault();
    save.mutate({ body: { host, token, ip: isAtHome ? ip.trim() : null } });
  }

  return (
    <details>
      <summary>Saját név, ingyen</summary>
      <p>
        Regisztrálj egy nevet a{" "}
        <a href="https://www.duckdns.org" target="_blank" rel="noreferrer">
          DuckDNS
        </a>{" "}
        vagy a{" "}
        <a href="https://myaddr.tools" target="_blank" rel="noreferrer">
          myaddr
        </a>{" "}
        oldalán. A szerver tanúsítványt kér hozzá a Let's Encrypttől, és magától megújítja.
      </p>
      <form onSubmit={submit} onChange={() => save.reset()}>
        <Field label="Név">
          {(field) => (
            <input
              {...field}
              required
              autoCapitalize="none"
              spellCheck={false}
              placeholder="nevem.duckdns.org"
              value={host}
              onChange={(event) => setHost(event.target.value)}
            />
          )}
        </Field>
        <Field label="Kulcs (token)" hint="A név szolgáltatójától kapod.">
          {(field) => (
            <input
              {...field}
              required
              type="password"
              autoComplete="off"
              value={token}
              onChange={(event) => setToken(event.target.value)}
            />
          )}
        </Field>
        <Check label="Csak az otthoni hálózaton használom" checked={isAtHome} onChange={setAtHome} />
        {isAtHome ? (
          <Field label="A szerver helyi IP-címe" hint="A routerben rögzítsd, hogy ne változzon.">
            {(field) => (
              <input
                {...field}
                required
                inputMode="decimal"
                placeholder="192.168.1.10"
                value={ip}
                onChange={(event) => setIp(event.target.value)}
              />
            )}
          </Field>
        ) : (
          <p className="hint">
            A név az internetes címedet követi. A routeren a 7443-as portot a szerverhez kell irányítanod. Így
            a bejelentkező oldalt bárki elérheti, ezért használj erős jelszót.
          </p>
        )}
        <p className="hint">
          A bekapcsolással elfogadod a{" "}
          <a href="https://letsencrypt.org/repository/" target="_blank" rel="noreferrer">
            Let's Encrypt feltételeit
          </a>
          . A név bekerül a tanúsítványok nyilvános jegyzékébe.
        </p>
        <Result error={save.error} />
        <button type="submit" disabled={save.isPending}>
          Név használata
        </button>
      </form>
    </details>
  );
}

function OwnCertificate() {
  const [certificate, setCertificate] = useState("");
  const [key, setKey] = useState("");
  const save = api.useMutation("put", "/web/https/certificate", {
    onSuccess: () => {
      setCertificate("");
      setKey("");
    },
  });

  function submit(event: FormEvent) {
    event.preventDefault();
    save.mutate({ body: { certificate, key } });
  }

  return (
    <details>
      <summary>Saját tanúsítvány</summary>
      <form onSubmit={submit}>
        <Field label="Tanúsítvány a teljes lánccal (fullchain.pem)">
          {(field) => (
            <textarea
              {...field}
              required
              rows={4}
              spellCheck={false}
              value={certificate}
              onChange={(event) => setCertificate(event.target.value)}
            />
          )}
        </Field>
        <Field label="Kulcs (privkey.pem)">
          {(field) => (
            <textarea
              {...field}
              required
              rows={4}
              spellCheck={false}
              autoComplete="off"
              value={key}
              onChange={(event) => setKey(event.target.value)}
            />
          )}
        </Field>
        <Result error={save.error} done={save.isSuccess && "Elmentve, már ezt használja."} />
        <button type="submit" disabled={save.isPending}>
          Mentés és bekapcsolás
        </button>
      </form>
    </details>
  );
}
