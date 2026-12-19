import { api } from "../api";
import type { PageProps } from "../app";
import { Card, ConfirmButton, CopyField, Page, Result } from "../ui";

export function PlayerPage({ user }: PageProps) {
  const renew = api.useMutation("post", "/web/users/{user_id}/key");
  // .../api/<key>/stremio/manifest.json
  const [address, rest] = user.addon_url.split("/api/");
  const key = rest?.split("/")[0];
  return (
    <Page title="Lejátszó" intro="Ezzel a címmel veszed fel a HunSource-ot a lejátszódba.">
      <Card title="Nuvio">
        <p>A Nuvio beállításaiban, a kiegészítőknél illeszd be ezt a címet:</p>
        <CopyField label="A kiegészítő címe" value={user.addon_url} />
        {/^https?:\/\/(localhost|127\.)/.test(user.addon_url) && (
          <p className="hint">
            Ez a cím csak ezen a gépen működik. Más eszközhöz nyisd meg ezt az oldalt a szerver hálózati
            címén, és onnan másold ki.
          </p>
        )}
      </Card>
      <Card title="Stremio">
        <p>Ha ezen az eszközön van Stremio, egy kattintással felveheted.</p>
        <a className="button" href={user.addon_url.replace(/^https?:/, "stremio:")}>
          Megnyitás Stremióban
        </a>
      </Card>
      <Card title="Prowlarr, Sonarr, Radarr">
        <p>
          Ezek a programok is kereshetnek a trackereiden. Torznab-indexerként vedd fel, ezekkel az adatokkal:
        </p>
        <CopyField label="Torznab-cím" value={`${address}/api/torznab`} />
        <CopyField label="API-kulcs" value={key ?? ""} />
      </Card>
      <Card title="Új cím">
        <p>
          A cím a te kulcsodat tartalmazza, ezért bánj vele úgy, mint egy jelszóval. Ha illetéktelen kézbe
          került, kérj újat.
        </p>
        <ConfirmButton
          label="Új cím kérése"
          confirm="Új cím"
          disabled={renew.isPending}
          question="A régi cím azonnal megszűnik, minden lejátszóban fel kell venned az újat."
          onConfirm={() => renew.mutate({ params: { path: { user_id: user.id } } })}
        />
        <Result error={renew.error} done={renew.isSuccess && "Kész, fent már az új cím látszik."} />
      </Card>
    </Page>
  );
}
