---
title: Átköltözés StremHU Source-ról
description: Hogyan válts át eredeti StremHU Source-ról vagy saját forkról HunSource-ra adatvesztés és filmmásolás nélkül.
---

Ha eddig az eredeti **StremHU Source**-ot (`s4pp1/stremhu-source`) vagy annak egy forkját (pl. anime- és multi-manifest forkot) használtad, a HunSource beépített `import-stremhu` parancsával adatvesztés és a letöltött filmek átmásolása nélkül át tudsz költözni.

## Mi jön át, és mi nem?

| Automatikusan átjön | Kézzel újra megadandó első indítás után |
| :--- | :--- |
| Felhasználók és saját API-kulcsaik (add-on címek) | Webes jelszavak (az admint a **régi neveddel** hozd létre) |
| Streamlista-preferenciák és kizárások | TMDb API-kulcs (*Szerver* oldal) |
| Trackerfiókok (felhasználónév, jelszó, 2FA) | HunTorrent böngészős süti (*Trackerek* oldal) |
| `.torrent` fájlok és a már letöltött torrentek (hardlinkkel, 0 bájt másolással) | VPN WireGuard `.conf` fájl (*VPN* oldal, ha használtál) |
| Lejátszókban elmentett „Folytatás” lejátszási linkek *(ha megvan a `SESSION_SECRET`)* | — |

## Fork-specifikus és szerveres tudnivalók

- **Külön SSD + HDD felosztás (pl. NAS / CasaOS):** Ha a régi szerveren a beállítások (`/app/data/system`, `/database`, `/torrents`) SSD-n, a letöltések (`/app/data/downloads`) pedig nagy HDD-n voltak, csatold a HDD mappát `/data/downloads` alá. Mivel a forrás és a cél ugyanazon a lemezen marad, a hardlink másolás nélkül létrejön, és a HunSource a szabad tárhelyet is a HDD-ről méri.
- **Reverse proxy (Caddy, Nginx, Cloudflare Tunnel):** A régi `REVERSE_PROXY_DOMAIN`, `HOST_IP`, `LAN_URL`, `TAILSCALE_IP` változókra nincs szükség — ezek helyett egyetlen változó kell: `HUNSOURCE_PUBLIC_URL=https://sajat-domain.hu`. A kiegészítő logója `/logo.png` címen is elérhető (a `/icon.png` mellett), így a meglévő Cloudflare Tunnel / proxy útvonalszűrők változtatás nélkül működnek.
- **Multi-manifest fork végpontok (`/stremio-lan`, `/stremio-tailscale`):** A HunSource egységes `/api/{api_key}/stremio/manifest.json` címet használ (Split-DNS vagy `HUNSOURCE_PUBLIC_URL` mellett LAN-on, Tailscale-en és külső hálózaton is ugyanaz a cím jó). Ha valamelyik lejátszón még régi `-lan` vagy `-tailscale` link volt felvéve, cseréld le sima `/stremio/`-ra.
- **Anime-forkok:** A Kitsu, MyAnimeList (MAL), abszolút epizódszámozás, valamint az ASS és WebVTT feliratok alapból részei a HunSource-nak.
- **`SESSION_SECRET` környezeti változóból:** Ha a régi szerver környezeti változóból kapta a `SESSION_SECRET`-et (nem létezik `system/session_secret` fájl), az `import-stremhu` előtt írd be annak értékét a `system/session_secret` fájlba (`chmod 600`), különben a lejátszók korábban elmentett „Folytatás” linkjei érvénytelenné válnak.

## Próbáld ki először éles váltás nélkül

A két szerver futhat egymás mellett is külön adatmappával és másik porton (pl. `7072`), és egyetlen lejátszóba felvéve kipróbálhatod. **Ne seedeld ugyanazt a torrentet párhuzamosan mindkét szerverről ugyanazzal a trackerfiókkal!**

## Átköltözés lépésről lépésre

1. **Készíts biztonsági mentést** a régi szerver adatmappájáról (`/app/data`), legalább a benne lévő `system` mappáról (`system/database/app.db`).
2. **Állítsd le a régi szervert**, és gondoskodj róla, hogy ne induljon újra magától.
3. **Csatold a mappákat** a `compose.yaml` fájlban:

   Egymappás felállásnál (minden egy lemezen):
   ```yaml
       volumes:
         - /ut/a/regi/data:/data
   ```

   Külön SSD + HDD felállásnál (ajánlott, ha eddig is így volt):
   ```yaml
       volumes:
         - /ut/a/regi/data:/data
         - /ut/a/hdd/downloads:/data/downloads
   ```
   *(Tipp: ha teljesen tiszta új SSD-mappát szeretnél a HunSource-nak, pl. `/home/user/hunsource/data:/data`, másold bele előtte a régi `system/database/app.db` fájlt és a `system/session_secret` fájlt, a HDD letöltési mappát pedig ugyanúgy csatold `/data/downloads` alá — így az eredeti StremHU mappa egyetlen bájtja sem változik!)*

4. **Ha a `SESSION_SECRET` környezeti változóban volt**, mentsd ki belőle `system/session_secret` fájlba (pl. `umask 077`, ne írd ki naplóba).
5. **Futtasd az adatátvételt** egyszer `root` joggal (mert a régi szerver rootként futott):

   ```sh
   docker compose run --rm --user root hunsource python -m hunsource import-stremhu
   ```

   Ha a szervereden nincs `docker compose` v2 (csak régebbi `docker-compose` vagy CasaOS), közvetlen `docker run`-nal is futtatható:

   ```sh
   docker run --rm --network none --user root \
     -v /ut/a/data:/data \
     -v /ut/a/hdd/downloads:/data/downloads \
     ghcr.io/levfero/hunsource-plugin:latest \
     python -m hunsource import-stremhu
   ```

6. **Indítsd el a HunSource-t** ugyanazon a porton (`7070`), mint a régi szervert (reverse proxy mögött `HUNSOURCE_PUBLIC_URL` megadásával):

   ```sh
   docker compose up -d
   ```

7. **Első belépés azonnal indulás után:** nyisd meg böngészőben a szerver címét, és hozd létre a rendszergazdát **a régi admin felhasználóneveddel** (ezzel új jelszót kap). Ezután add meg a TMDb API-kulcsot (*Szerver*), a HunTorrent sütit (*Trackerek*), és ha használtál VPN-t, a WireGuard fájlt (*VPN*).

:::tip[Lejátszók frissítése (Nuvio / Stremio)]
A korábban felvett kiegészítő-címek azonnal működnek tovább. A Nuvio és a Stremio viszont gyorsítótárazza a régi logót, nevet és katalóguslistát — frissítsd (*Reload/Refresh*) a kiegészítőt (vagy add hozzá újra ugyanazzal az URL-lel), hogy megjelenjen az új HunSource logó és a **HunSource – Letöltve** katalógussor is.
:::

## Visszaállás a régi szerverre

A régi szerver adatbázisát a HunSource csak olvasta, és a letöltött filmek hardlinkkel mindkét helyen megvannak (csak egyszer foglalnak helyet). Ha bármi gond adódik:
1. Állítsd le a HunSource-t.
2. Indítsd újra a régi StremHU Source konténert a saját mappájával.

:::caution[Seedkötelezettség (Hit & Run)]
A két program külön adatbázist vezet. Ami új torrentet az átállás után töltesz le a HunSource-ban, azt a régi StremHU visszaindítva nem látja és nem seedeli — ezért a visszaállást csak vészhelyzetben használd, ne napi oda-vissza kapcsolgatásra!
:::

## Ha 1–2 hét után biztosan maradsz

Amíg a régi szerver fájljai a letöltési mappában vannak, addig a régi torrentek törlése a HunSource-ban nem szabadít fel helyet a lemezen (a hardlink miatt a régi név még tartja a fájlt). Ha már biztosan nem térsz vissza:

```sh
docker compose stop
docker compose run --rm -it hunsource python -m hunsource forget-stremhu
docker compose up -d
```

Ne felejtsd el a saját szervermentéseidbe is felvenni az új HunSource adatokat (`hunsource.db`, `signing.key`, `torrents/`), és szükség esetén kivenni belőlük a törölt régi `system/database/app.db`-t.
