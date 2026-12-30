import { api } from "../api";
import type { PageProps } from "../app";
import { IS_DEMO } from "../demo";
import { rich, t } from "../language";
import { Help } from "../puli";
import { Card, ConfirmButton, CopyField, Elsewhere, Page, Result } from "../ui";
import { StorageUsage } from "./users";

const AIOMETADATA = "https://aiometadatafortheweebs.midnightignite.me/configure/#configuration";
// The published copy, because a TV or a phone may not reach this server by the address that is open here.
const COLLECTIONS = "https://levfero.github.io/HunSource-plugin/nuvio-collections-levfero.json";

export function PlayerPage({ user }: PageProps) {
  const renew = api.useMutation("post", "/web/users/{user_id}/key");
  // .../api/<key>/stremio/manifest.json
  const [address, rest] = user.addon_url.split("/api/");
  const key = rest?.split("/")[0];
  return (
    <Page title={t("Lejátszó")} intro={t("Ezzel a címmel veszed fel a HunSource-ot a lejátszódba.")}>
      <Card
        title="Nuvio"
        aside={
          <Help about={t("Melyik címet add meg?")}>
            <p>
              {t(
                "A lejátszó azon a címen éri el a szervert, amelyiken most megnyitottad ezt az oldalt. Nyisd meg tehát úgy, ahogy a lejátszód is el fogja érni.",
              )}
            </p>
            <p>
              {t(
                "A localhost csak ezen a gépen működik, a 192.168-cal kezdődő az otthoni hálózaton. Ha a lejátszód ragaszkodik a https-hez, azt a Szerver oldalon kapcsolhatod be.",
              )}
            </p>
          </Help>
        }
      >
        <p>{t("A Nuvio beállításaiban, a kiegészítőknél illeszd be ezt a címet:")}</p>
        <CopyField label={t("A kiegészítő címe")} value={user.addon_url} />
        {/^https?:\/\/(localhost|127\.)/.test(user.addon_url) && (
          <p className="hint">
            {t(
              "Ez a cím csak ezen a gépen működik. Más eszközhöz nyisd meg ezt az oldalt a szerver hálózati címén, és onnan másold ki.",
            )}
          </p>
        )}
      </Card>
      <Card title="Stremio">
        <p>{t("Ha ezen az eszközön van Stremio, egy kattintással felveheted.")}</p>
        <a className="button" href={user.addon_url.replace(/^https?:/, "stremio:")}>
          {t("Megnyitás Stremióban")}
        </a>
      </Card>
      <Catalogues />
      <Collections />
      <Card title="Prowlarr, Sonarr, Radarr">
        <p>
          {t(
            "Ezek a programok is kereshetnek a trackereiden. Torznab-indexerként vedd fel, ezekkel az adatokkal:",
          )}
        </p>
        <CopyField label={t("Torznab-cím")} value={`${address}/api/torznab`} />
        <CopyField label={t("API-kulcs")} value={key ?? ""} />
      </Card>
      <Card title={t("Tárhely")}>
        <StorageUsage used={user.used_storage_bytes} limitGb={user.max_storage_gb} />
      </Card>
      <Card title={t("Új cím")}>
        <p>
          {t(
            "A cím a te kulcsodat tartalmazza, ezért bánj vele úgy, mint egy jelszóval. Ha illetéktelen kézbe került, kérj újat.",
          )}
        </p>
        <ConfirmButton
          label={t("Új cím kérése")}
          confirm={t("Új cím")}
          disabled={renew.isPending}
          question={t("A régi cím azonnal megszűnik, minden lejátszóban fel kell venned az újat.")}
          onConfirm={() => renew.mutate({ params: { path: { user_id: user.id } } })}
        />
        <Result error={renew.error} done={renew.isSuccess && t("Kész, fent már az új cím látszik.")} />
      </Card>
    </Page>
  );
}

/** We only find what can be played; what there is to watch comes from another add-on. */
function Catalogues() {
  return (
    <Card
      title={t("Tipp: katalógus a HunSource mellé")}
      aside={
        <Help about={t("Miért kell katalógus?")}>
          <p>
            {t(
              "A HunSource csak azt mondja meg, honnan játszható le egy film. A kezdőképernyő sávjait, a Felfedezés kategóriáit, a borítókat és a leírásokat egy másik kiegészítő adja.",
            )}
          </p>
          <p>
            {t(
              "Az AIOMetadata nem a miénk: egy önkéntes ingyenes szolgáltatása. A trackereidhez és a HunSource-hoz nem fér hozzá.",
            )}
          </p>
        </Help>
      }
    >
      <p>
        {t(
          "Az AIOMetadata ingyenes, testre szabható, és magyarul is ad leírásokat. Beállíthatod egyénileg, vagy kezdheted ezzel a kész beállítással: magyar nyelv, 187 katalógus filmekkel, sorozatokkal és animékkel.",
        )}
      </p>
      {IS_DEMO ? (
        <a className="button" href="./aiometadata-config-levfero.json" download>
          {t("Kész beállítás letöltése")}
        </a>
      ) : (
        <a className="button" href="/aiometadata-config-levfero.json" download>
          {t("Kész beállítás letöltése")}
        </a>
      )}
      <ol className="steps">
        <li>
          {rich("Nyisd meg ezt az oldalt: {link}", {
            link: <Elsewhere href={AIOMETADATA}>AIOMetadata</Elsewhere>,
          })}
        </li>
        <li>{t("Az Import Configuration gombbal töltsd be a letöltött fájlt.")}</li>
        <li>
          {t(
            "Az Integrations menüben add meg az MDBList-kulcsodat, enélkül nem enged menteni. A Get Key linkkel ingyen kérhetsz.",
          )}
        </li>
        <li>
          {t(
            "Save Configuration: adj meg egy jelszót, ezzel tudod később módosítani. A kapott Install URL-t ugyanúgy vedd fel a lejátszóba, mint a HunSource címét.",
          )}
        </li>
      </ol>
    </Card>
  );
}

/** Folders for the home screen of Nuvio. They only work with the catalogues of the setup above. */
function Collections() {
  return (
    <Card title={t("Tipp: magyar gyűjtemények a Nuvióba")}>
      <p>
        {t(
          "Mappákba rendezi a Nuvio kezdőképernyőjét: 10 streamingszolgáltató és 21 műfaj, magyar feliratú képekkel. A fenti AIOMetadata-beállítás katalógusait használja, ezért előbb azt vedd fel.",
        )}
      </p>
      <CopyField label={t("A gyűjtemények címe")} value={COLLECTIONS} />
      <ol className="steps">
        <li>
          {t("A Nuvióban nyisd meg: Beállítások → Tartalom és felfedezés → Gyűjtemények → Importálás.")}
        </li>
        <li>{t("Android TV-n válaszd az URL-ből lehetőséget, és add meg a fenti címet.")}</li>
        <li>
          {rich(
            "Telefonon és számítógépen {link}, másold ki a teljes szöveget, és illeszd be. Ez lecseréli a meglévő gyűjteményeidet.",
            { link: <Elsewhere href={COLLECTIONS}>{t("nyisd meg a fájlt")}</Elsewhere> },
          )}
        </li>
      </ol>
    </Card>
  );
}
