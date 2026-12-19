import { type FormEvent, useState } from "react";
import { api } from "../api";
import { Badge, Card, ConfirmButton, Field, Loaded, Result } from "../ui";

/** A part of the page about the server. */
export function HttpsCard() {
  const https = api.useQuery("get", "/web/https");
  const choose = api.useMutation("put", "/web/https");
  return (
    <Card title="Titkosított kapcsolat (HTTPS)">
      <p>
        Egyes lejátszók és böngészők csak így fogadják el a kiegészítőt. A mostani címed mellette ugyanúgy
        működik tovább.
      </p>
      <Loaded query={https}>
        {({ source, port, problem, local_address }) => (
          <>
            {source !== "off" && !problem && <Badge>Aktív</Badge>}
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
              (local_address ? (
                <p>
                  Nyisd meg ezt a címet, és a <em>Lejátszó</em> oldalon onnan másold ki a kiegészítő címét:
                  <br />
                  <a href={local_address}>{local_address}</a>
                </p>
              ) : (
                <p>
                  A címéhez nyisd meg ezt az oldalt a szerver helyi IP-címén, például:{" "}
                  <code>http://192.168.1.10:7070</code>
                </p>
              ))}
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
      <OwnCertificate />
    </Card>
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
