---
title: Hibaelhárítás
description: A leggyakoribb hibák, és mit tegyél.
---

Először nézd meg a **Napló** oldalt, és kapcsold be a **Csak a hibák és figyelmeztetések** szűrőt. Ha a kezelőoldal sem nyílik meg, a szerveren:

```sh
docker compose ps
docker compose logs --tail 200
```

## Nem nyílik meg az oldal

- **Más eszközről nem megy, a szerveren igen:** ne `localhost` címet használj, hanem a szerver hálózati címét. Linuxon `hostname -I`, Windowson `ipconfig` írja ki.
- **Sehol nem megy:** a `docker compose ps` szerint fut? Ha újra meg újra elindul, a napló végén ott az ok.
- **Tegnap még ment:** a szerver új címet kaphatott. A routeredben rögzítsd a címét.

### Foglalt a port

Ha a Docker azt írja, hogy `port is already allocated`, a `compose.yaml` fájlban írd át a **bal oldali** számot, például `"7071:7070"`, és a 7071-es porton nyisd meg.

A 6881-esnél mindkét oldalt át kell írni, és ugyanezt a számot meg kell adni a **Szerver → Torrentforgalom → Kapcsolódás a többi letöltőhöz** részben is.

### „A szerver nem írhat a letöltések mappájába”

Van találat, de a lejátszás nem indul, a naplóban pedig ez áll: `Permission denied`. Saját mappát adtál meg, és vagy nem jó az útvonala, vagy a programnak nincs hozzá joga.

1. **Előbb nézd meg, jó lemezre mutat-e.** A kiírt méretnek a nagy lemezedével kell egyeznie:

   ```sh
   docker compose exec hunsource df -h /data/downloads
   ```

   Ha a rendszerlemezed méretét látod, elírás van a `compose.yaml` fájlban. Két helyen szokott lenni:

   - **a kettőspont jobb oldalán:** itt pontosan `/data/downloads` legyen, nem `/downloads`
   - **a bal oldalán:** ha a megadott mappa nem létezik, a Docker szó nélkül létrehoz egy üreset a rendszerlemezen

   ```yaml
       volumes:
         - /home/hunsource:/data
         - /srv/nagy-lemez/hunsource:/data/downloads
   ```

   Javítsd ki, majd `docker compose up -d`. OpenMediaVaulton a lemezek útvonala így kezdődik: `/srv/dev-disk-by-uuid-`.

2. **Add oda a mappát a programnak**, amely az 1000-es felhasználóval fut:

   ```sh
   sudo chown -R 1000:1000 /a/mappád
   docker compose restart
   ```

## A lejátszó nem veszi fel a kiegészítőt

- A cím `localhost`-tal vagy `127.0.0.1`-gyel kezdődik: nyisd meg a kezelőoldalt a hálózati címén, és onnan másold ki.
- Csak `https` címet fogad el: kapcsold be a [HTTPS-t](../https-vpn/).
- A web.nuvio.tv oldalon: a böngésződben [engedélyezned kell a helyi hálózatot](../nuvio/#nuvio-a-böngészőben).
- Az otthoni HTTPS-cím sem nyílik meg: egyes routerek letiltják az olyan neveket, amelyek helyi címre mutatnak (DNS rebind védelem). Tegyél kivételt a `local-ip.medicmobile.org` névre, vagy állíts be másik DNS-szervert, például `1.1.1.1`.

## Üres a lejátszó kezdőképernyője

Ez nem hiba: a HunSource nem ad katalógust. [Vegyél fel mellé egyet.](../catalogue/)

## Nincs találat egy filmhez

Ha van oka, a lista helyén egy ⚠️ jelű sor mondja el. A gyakoribbak:

| Mit ír | Mit tegyél |
| :--- | :--- |
| A beállításaid mind a(z) … találatot elrejtik | a **Streamlistán** lazíts a szűrőkön |
| Nincs beállított tracker | add meg a fiókodat a **Trackerek** oldalon |
| … most nem érhető el | a tracker oldala áll, próbáld később |
| Ez a korhatárod fölött van | a [korhatár](../family/) miatt; rendszergazda állíthatja |
| A VPN most nem kapcsolódik | nézd meg a **VPN** oldalt |

Ha semmit nem ír, akkor a trackereiden nincs fent. Próbáld meg a lejátszó keresőjében a címét beírni: az a trackereken is keres, név szerint.

Ha biztosan fent van, mégsem jön elő, a **Napló** megmutatja, hol akadt el: [Miért nem talált semmit?](../how-it-works/#miért-nem-talált-semmit)

## A tracker nem fogad el

- Próbáld ki ugyanazt a nevet és jelszót a tracker saját oldalán.
- Kétlépcsős belépésnél a **titkos kulcsot** kell megadnod, nem a hatjegyű kódot.
- Ha ott jó, itt mégsem, add meg [tartaléknak a böngésződ sütijét is](../setup/#1-trackerfiókok).
- **A sütit** abból a böngészőből másold ki, amelyikben most a HunSource oldalát is használod. Ha a tracker oldalán kijelentkezel, új sütire lehet szükség.

## Akadozik, vagy lassan indul

1. **Kevés a seeder.** Válassz olyat, amelyiknél több van.
2. **Túl nagy a fájl.** Egy 4K Remux 60–100 Mbit/s-ot is kérhet. Próbálj 1080p-t.
3. **A wifi lassú.** A szervert kösd kábelre, és ha lehet, a tévét is.
4. **Lassú a lemez.** SD-kártya helyett SSD-t vagy merevlemezt használj.
5. **Zárt a 6881-es port.** Ha megnyitod a routereden, több letöltő ér el.

## Van hang, de nincs kép, vagy fordítva

A lejátszód nem ismeri a formátumot, mert a HunSource nem alakít át semmit. A **Streamlista → Ezeket ne mutassa** részben rejtsd el az **AV1**, az **x265** vagy a **HDR** változatokat. Ha a hang hiányzik, válassz másik találatot, vagy próbálj másik lejátszót.

## Betelt a lemez

A **Szerver → Tárhely** részben adj meg korlátot vagy rövidebb időt, a **Torrentek** oldalon pedig kézzel is törölhetsz. Amit még seedelned kell, azt a szerver magától nem törli, ezért ha kevés a hely, nagyobb lemez kellhet.

## Elfelejtett jelszó

```sh
docker compose exec hunsource python -m hunsource reset-password NÉV
```

## Frissítés után rossz lett

Állítsd vissza a frissítés előtti [mentést](../usage/#biztonsági-mentés), és a `compose.yaml` fájlban a `latest` helyett adj meg egy korábbi változatot.
