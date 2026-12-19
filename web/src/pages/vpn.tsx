import { type ChangeEvent, type SubmitEvent, useState } from "react";
import { api, type Schemas } from "../api";
import { ago } from "../format";
import { rich, t } from "../language";
import { Help } from "../puli";
import { Card, ConfirmButton, Fact, Field, Loaded, Page, Result } from "../ui";

type Vpn = Schemas["VpnView"];

export function VpnPage() {
  const vpn = api.useQuery("get", "/web/vpn", {}, { refetchInterval: 2000 });
  return (
    <Page
      isWide
      title="VPN"
      intro={t(
        "Csak a torrentforgalom megy át rajta. A lejátszás, a keresés és ez a felület a szokásos hálózaton marad.",
      )}
    >
      <div className="columns">
        <div>
          <Loaded query={vpn}>
            {(state) => (
              <>
                <Switch vpn={state} />
                <Servers vpn={state} />
              </>
            )}
          </Loaded>
        </div>
        <NewServer />
      </div>
    </Page>
  );
}

function Switch({ vpn }: { vpn: Vpn }) {
  const change = api.useMutation("put", "/web/vpn");
  const state = !vpn.is_on ? "off" : vpn.connected_since ? "works" : "problem";
  const description = !vpn.is_on
    ? t("A torrentek közvetlenül, a saját IP-címeddel forgalmaznak.")
    : vpn.connected_since
      ? t("A torrentforgalom a VPN-en megy. Kapcsolódott: {when}.", { when: ago(vpn.connected_since) })
      : t("Kapcsolódás… Addig a torrentforgalom áll.");
  return (
    <Card
      title={
        <>
          <span className={`dot ${state}`} aria-hidden="true" />
          {vpn.is_on ? t("Bekapcsolva") : t("Kikapcsolva")}
        </>
      }
      aside={
        <Help about={t("Mit csinál a VPN?")}>
          <p>
            {t(
              "A torrentek forgalmát egy másik szerveren vezeti át, így a többi letöltő annak a címét látja, nem a tiédet.",
            )}
          </p>
          <p>
            {t(
              "Ha a kapcsolat megszakad, a torrentek megállnak, és maguktól folytatódnak, amint újra él. Közvetlenül sosem forgalmaznak, amíg a VPN be van kapcsolva. Ami már letöltődött, közben is lejátszható.",
            )}
          </p>
          <p>
            {t(
              "Mások ilyenkor nem tudnak hozzád kapcsolódni, ezért lassabb lehet a feltöltés. Egyes trackerek szabályzata korlátozza a VPN-t, ezért előbb nézd meg.",
            )}
          </p>
        </Help>
      }
    >
      <p>{description}</p>
      {vpn.problem && <p className="error">{vpn.problem}</p>}
      {vpn.is_on ? (
        <ConfirmButton
          label={t("Kikapcsolás")}
          confirm={t("Kikapcsolás")}
          disabled={change.isPending}
          question={t("A futó torrentek is azonnal a saját IP-címeddel folytatják.")}
          onConfirm={() => change.mutate({ body: { is_on: false } })}
        />
      ) : (
        <button
          type="button"
          className="primary"
          disabled={change.isPending || vpn.servers.length === 0}
          onClick={() => change.mutate({ body: { is_on: true } })}
        >
          {t("Bekapcsolás")}
        </button>
      )}
      {vpn.is_on && <Test />}
      <Result error={change.error} />
    </Card>
  );
}

function Test() {
  const test = api.useMutation("post", "/web/vpn/test");
  const found = test.data;
  const isHidden = found && found.own_address !== null && found.address !== found.own_address;
  return (
    <>
      {found && (
        <dl className="numbers">
          <Fact
            label={t("Mások ezt a címet látják")}
            value={[found.address, found.country].filter(Boolean).join(", ")}
          />
          <Fact label={t("A saját címed")} value={found.own_address ?? "?"} />
          <Fact label={t("Válaszidő")} value={`${found.milliseconds} ms`} />
        </dl>
      )}
      <Result
        error={
          found && found.address === found.own_address
            ? new Error(t("A két cím egyforma, a VPN nem rejti el a tiédet."))
            : test.error
        }
        done={isHidden && t("Működik: a VPN elrejti a saját címedet.")}
      />
      <button type="button" disabled={test.isPending} onClick={() => test.mutate({})}>
        {test.isPending ? t("Ellenőrzés…") : t("VPN ellenőrzése")}
      </button>
    </>
  );
}

function Servers({ vpn }: { vpn: Vpn }) {
  const use = api.useMutation("post", "/web/vpn/servers/{server_id}/use");
  const remove = api.useMutation("delete", "/web/vpn/servers/{server_id}");
  if (vpn.servers.length === 0) {
    return null;
  }
  return (
    <Card title={t("Szerverek")}>
      {vpn.servers.length > 1 && (
        <p className="hint">{t("Ha az egyik egy percig nem válaszol, automatikusan a következő jön.")}</p>
      )}
      <ul className="list">
        {vpn.servers.map((server) => {
          const params = { path: { server_id: server.id } };
          return (
            <li key={server.id}>
              <div>
                <strong>{server.name}</strong>{" "}
                {server.is_active && <span className="hint">{t("(ezt használja)")}</span>}
                <small className="hint">{server.endpoint}</small>
              </div>
              {!server.is_active && (
                <button type="button" disabled={use.isPending} onClick={() => use.mutate({ params })}>
                  {t("Ezt használja")}
                </button>
              )}
              <ConfirmButton
                label={t("Törlés")}
                confirm={t("Törlés")}
                disabled={remove.isPending}
                question={t("Törlöd ezt a szervert: {name}?", { name: server.name })}
                onConfirm={() => remove.mutate({ params })}
              />
            </li>
          );
        })}
      </ul>
      <Result error={use.error ?? remove.error} />
    </Card>
  );
}

function NewServer() {
  const [name, setName] = useState("");
  const [config, setConfig] = useState("");
  const add = api.useMutation("post", "/web/vpn/servers", {
    onSuccess: () => {
      setName("");
      setConfig("");
    },
  });

  async function readFile(event: ChangeEvent<HTMLInputElement>) {
    const file = event.target.files?.[0];
    event.target.value = "";
    if (file) {
      setConfig(await file.text());
      setName((name) => name || file.name.replace(/\.conf$/i, ""));
    }
  }

  function submit(event: SubmitEvent) {
    event.preventDefault();
    add.mutate({ body: { name, config } });
  }

  return (
    <Card title={t("Új szerver")}>
      <p>
        {rich(
          "A VPN-szolgáltatód oldalán tölts le egy WireGuard-konfigurációt ({extension}), lehetőleg olyan szerverhez, amely engedi a torrentezést. Ugyanazt a fájlt más eszközön ne használd.",
          { extension: <code>.conf</code> },
        )}
      </p>
      <form onSubmit={submit}>
        <Field label={t("Fájl")}>
          {(field) => <input {...field} type="file" accept=".conf" onChange={readFile} />}
        </Field>
        <Field label={t("Vagy illeszd be a tartalmát")}>
          {(field) => (
            <textarea
              {...field}
              required
              rows={6}
              spellCheck={false}
              autoComplete="off"
              value={config}
              onChange={(event) => setConfig(event.target.value)}
            />
          )}
        </Field>
        <Field label={t("Név")} hint={t("Például: Budapest.")}>
          {(field) => (
            <input
              {...field}
              required
              maxLength={100}
              value={name}
              onChange={(event) => setName(event.target.value)}
            />
          )}
        </Field>
        <Result error={add.error} done={add.isSuccess && t("Elmentve.")} />
        <button type="submit" className="primary" disabled={add.isPending}>
          {t("Hozzáadás")}
        </button>
      </form>
    </Card>
  );
}
