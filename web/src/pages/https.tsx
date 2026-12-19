import { type SubmitEvent, useState } from "react";
import { api } from "../api";
import { rich, t } from "../language";
import { Help } from "../puli";
import { Badge, Card, Check, ConfirmButton, Elsewhere, Field, Loaded, Result } from "../ui";

/** A part of the page about the server. */
export function HttpsCard() {
  const https = api.useQuery("get", "/web/https", undefined, {
    refetchInterval: (query) => (query.state.data?.is_waiting ? 3000 : false),
  });
  const choose = api.useMutation("put", "/web/https");
  return (
    <Card
      title={t("Titkosított kapcsolat (HTTPS)")}
      aside={
        <Help about={t("Melyiket válaszd?")}>
          <p>
            {t(
              "Ha csak otthon nézel filmet, a „Bekapcsolás az otthoni hálózaton” elég: egy kattintás, és nem kell hozzá semmit regisztrálni.",
            )}
          </p>
          <p>
            {t(
              "Ha az otthonodon kívülről is el akarod érni a szervert, kérj ingyen saját nevet. A tanúsítványt a szerver intézi hozzá, de a routeredben a portot neked kell megnyitnod.",
            )}
          </p>
          <p>{t("Saját tanúsítványt akkor adj meg, ha már van egy a saját nevedhez.")}</p>
        </Help>
      }
    >
      <p>
        {t(
          "Egyes lejátszók és böngészők csak így fogadják el a kiegészítőt. A mostani címed mellette ugyanúgy működik tovább.",
        )}
      </p>
      <Loaded query={https}>
        {({ source, port, problem, is_waiting, address }) => (
          <>
            {is_waiting && (
              <p role="status">
                {t("A tanúsítvány igénylése folyamatban. Ez néhány percig tart, addig elnavigálhatsz.")}
              </p>
            )}
            {source !== "off" && !problem && !is_waiting && <Badge>{t("Aktív")}</Badge>}
            {problem && <p className="error">{problem}</p>}
            {source === "off" && (
              <button
                type="button"
                className="primary"
                disabled={choose.isPending}
                onClick={() => choose.mutate({ body: { source: "local" } })}
              >
                {choose.isPending ? t("Bekapcsolás…") : t("Bekapcsolás az otthoni hálózaton")}
              </button>
            )}
            {source === "local" &&
              (address ? (
                <p>
                  {rich("Nyisd meg ezt a címet, és a {page} oldalon onnan másold ki a kiegészítő címét:", {
                    page: <em>{t("Lejátszó")}</em>,
                  })}
                  <br />
                  <a href={address}>{address}</a>
                </p>
              ) : (
                <p>
                  {rich("A címéhez nyisd meg ezt az oldalt a szerver helyi IP-címén, például: {address}", {
                    address: <code>http://192.168.1.10:7070</code>,
                  })}
                </p>
              ))}
            {source === "name" && address && !is_waiting && (
              <p>
                {rich(
                  "A szerver ezen a néven érhető el. Nyisd meg, és a {page} oldalon onnan másold ki a kiegészítő címét:",
                  { page: <em>{t("Lejátszó")}</em> },
                )}
                <br />
                <a href={address}>{address}</a>
              </p>
            )}
            {source === "own" && (
              <p>
                {t(
                  "A saját tanúsítványoddal működik, a {port}-es porton: azon a néven nyisd meg, amelyre kiállították.",
                  { port },
                )}
              </p>
            )}
            {source !== "off" && (
              <ConfirmButton
                label={t("Kikapcsolás")}
                confirm={t("Kikapcsolás")}
                disabled={choose.isPending}
                question={t(
                  "A https-sel kezdődő címek nem fognak működni. A lejátszókban, ahol ilyet adtál meg, újra fel kell venned a kiegészítőt.",
                )}
                onConfirm={() => choose.mutate({ body: { source: "off" } })}
              />
            )}
            <Result error={choose.error} />
          </>
        )}
      </Loaded>
      <p className="hint">
        {t(
          "Az otthoni hálózathoz egy ingyenes, nyilvános tanúsítványt használ (local-ip.medicmobile.org). Ez a kompatibilitáshoz kell, a kulcsát bárki ismerheti, ezért az internet felé ne ezt használd.",
        )}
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

  function submit(event: SubmitEvent) {
    event.preventDefault();
    save.mutate({ body: { host, token, ip: isAtHome ? ip.trim() : null } });
  }

  return (
    <details>
      <summary>{t("Saját név, ingyen")}</summary>
      <p>
        {rich(
          "Regisztrálj egy nevet a {duckdns} vagy a {myaddr} oldalán. A szerver tanúsítványt kér hozzá a Let's Encrypttől, és magától megújítja.",
          {
            duckdns: <Elsewhere href="https://www.duckdns.org">DuckDNS</Elsewhere>,
            myaddr: <Elsewhere href="https://myaddr.tools">myaddr</Elsewhere>,
          },
        )}
      </p>
      <form onSubmit={submit} onChange={() => save.reset()}>
        <Field label={t("Név")}>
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
        <Field label={t("Kulcs (token)")} hint={t("A név szolgáltatójától kapod.")}>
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
        <Check label={t("Csak az otthoni hálózaton használom")} checked={isAtHome} onChange={setAtHome} />
        {isAtHome ? (
          <Field label={t("A szerver helyi IP-címe")} hint={t("A routerben rögzítsd, hogy ne változzon.")}>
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
            {t(
              "A név az internetes címedet követi. A routeren a 7443-as portot a szerverhez kell irányítanod. Így a bejelentkező oldalt bárki elérheti, ezért használj erős jelszót.",
            )}
          </p>
        )}
        <p className="hint">
          {rich("A bekapcsolással elfogadod a {terms}. A név bekerül a tanúsítványok nyilvános jegyzékébe.", {
            terms: (
              <Elsewhere href="https://letsencrypt.org/repository/">
                {t("Let's Encrypt feltételeit")}
              </Elsewhere>
            ),
          })}
        </p>
        <Result error={save.error} />
        <button type="submit" disabled={save.isPending}>
          {t("Név használata")}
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

  function submit(event: SubmitEvent) {
    event.preventDefault();
    save.mutate({ body: { certificate, key } });
  }

  return (
    <details>
      <summary>{t("Saját tanúsítvány")}</summary>
      <form onSubmit={submit}>
        <Field label={t("Tanúsítvány a teljes lánccal (fullchain.pem)")}>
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
        <Field label={t("Kulcs (privkey.pem)")}>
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
        <Result error={save.error} done={save.isSuccess && t("Elmentve, már ezt használja.")} />
        <button type="submit" disabled={save.isPending}>
          {t("Mentés és bekapcsolás")}
        </button>
      </form>
    </details>
  );
}
