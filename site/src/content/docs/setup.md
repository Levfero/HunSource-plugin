---
title: Első beállítás
description: Trackerfiók, TMDb-kulcs és a lejátszó, öt perc alatt.
---

A HunSource kezelőoldalán dolgozol végig, például: `http://192.168.1.10:7070`. Mindig a szerver hálózati címén nyisd meg, ne `localhost` néven, mert a lejátszó is ezt a címet kapja meg.

## 1. Trackerfiókok

A **Trackerek** oldalon az **Új tracker** kártyán válaszd ki a listából a trackert, majd írd be a neved és a jelszavad. A szerver rögtön belép, és csak akkor menti el, ha sikerült. A jelszavaid a saját szervereden maradnak.

Alatta csak azok a trackerek látszanak, amelyeket már beállítottál. Itt módosíthatod vagy távolíthatod el a fiókot.

![A Trackerek oldal](../../images/hu/trackers.webp)

**Ha a tracker a jó jelszót sem fogadja el:** egyes oldalak belépésénél olyan ellenőrzés van, amelyet program nem tud teljesíteni, ilyen lehet az IPTorrents. Pipáld be a **Tartaléknak a böngészőm sütijét is megadom** sort, és másold be a böngésződ sütijét; az oldal lépésről lépésre elmondja, hogyan. A HunSource előbb a jelszóval próbálkozik, és csak akkor lép be a sütivel, ha a tracker azt elutasította. Ha a süti lejár, a HunSource jelzi, és újat kell megadnod.

**HunTorrent:** ide csak sütivel lehet belépni, ezért itt jelszót nem is kér.

## 2. TMDb-kulcs

Nem kötelező, de ajánlott: ezzel több magyar sorozatot talál meg, és a [korhatárhoz](../family/) is kell. Ingyenes.

1. Regisztrálj a [themoviedb.org](https://www.themoviedb.org/) oldalon.
2. A fiókod beállításainál, az **API** résznél kérj kulcsot.
3. Másold be a **Szerver → TMDb** mezőbe.

A HunSource a TMDb API-t használja, de a TMDb nem támogatja és nem hitelesítette.

## 3. A lejátszó

A **Lejátszó** oldalon másold ki **A kiegészítő címét**, és illeszd be a lejátszódba:

- **Nuvio:** Beállítások → Tartalom és felfedezés → Kiegészítők. Részletesen, a telepítéssel együtt: [Nuvio](../nuvio/).
- **Stremio:** ugyanezen az eszközön a **Megnyitás Stremióban** gombbal, máshol a kiegészítők keresőjébe illesztve. Részletesen: [Stremio](../stremio/).
- **Kodi és Prowlarr / Sonarr / Radarr:** lásd az **Integrációk** menüpontban ([Kodi](../kodi/), [Prowlarr, Sonarr, Radarr](../torznab/)).

![A Lejátszó oldal](../../images/hu/player.webp)

:::caution
Ez a cím a kulcsodat is tartalmazza. Bánj vele úgy, mint egy jelszóval. Ha illetéktelenhez került, a **Lejátszó** oldal alján kérj újat.
:::

Ha a lejátszód csak `https` címet fogad el, kapcsold be a [HTTPS-t](../https-vpn/).

## 4. Katalógus

A HunSource csak a forrást adja. Ahhoz, hogy a Nuvióban filmeket láss a kezdőképernyőn, borítóval és leírással, egy [katalógus- és metaadat-kiegészítő](../catalogue/) is kell. Mi az AIOMetadatát ajánljuk.

## 5. Próba

Nyiss meg egy filmet a lejátszóban. A találatok 1–2 másodperc múlva megjelennek, a legtöbb seederrel rendelkező legelöl. Válassz egyet, és pár másodperc után elindul.

Nincs találat? Nézd meg a [hibaelhárítást](../troubleshooting/).
