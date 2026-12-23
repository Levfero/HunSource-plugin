---
title: Prowlarr, Sonarr, Radarr
description: Hogyan használhatod a HunSource-ot Torznab-indexerként a Prowlarrban, a Sonarrban és a Radarrban.
---

A **Radarr** (filmekhez) és a **Sonarr** (sorozatokhoz) automatikusan figyeli és beszerzi a kiválasztott címeket, a **Prowlarr** pedig egyetlen helyen kezeli a keresőket (indexereket), és szinkronizálja őket hozzájuk. A HunSource szabványos **Torznab-indexerként** köthető be beléjük.

Ezek nem a mi programjaink, mindig a hivatalos oldalukról vagy hivatalos Docker-képről telepítsd őket.

## Hogyan működik?

A Nuvio, a Stremio és a Kodi mellett ez egy másfajta felhasználás: itt **nem a HunSource tölti le és játssza le a filmet**. A HunSource csak **keres** az összes beállított trackereden, és átadja a talált `.torrent` fájlt.

A letöltést és a seedelést a saját, külön futó torrentkliensed (például qBittorrent, Transmission vagy Deluge) végzi a trackerfiókoddal. Előnye, hogy elég egyszer beállítanod a trackerfiókjaidat (és például a kétlépcsős belépést vagy a sütit) a HunSource-ban, és minden más program ezen keresztül kereshet rajtuk.

## Telepítés

Mindhárom program futtatható ugyanazon a szerveren (NAS, Raspberry Pi, Linux, Windows vagy macOS), általában Dockerben, egy torrentkliens mellett:

| Program | Mire való? | Hivatalos oldal |
| :--- | :--- | :--- |
| **Prowlarr** | indexerek közös kezelése | [prowlarr.com](https://prowlarr.com/) |
| **Sonarr** | sorozatok figyelése és letöltése | [sonarr.tv](https://sonarr.tv/) |
| **Radarr** | filmek figyelése és letöltése | [radarr.video](https://radarr.video/) |

## A HunSource felvétele

Nyisd meg a HunSource kezelőoldalán a **Lejátszó** oldalt, és keresd meg a **Prowlarr, Sonarr, Radarr** kártyát. Két adatra lesz szükséged:

- **Torznab-cím:** például `http://192.168.1.10:7070/api/torznab`
- **API-kulcs:** a saját felhasználód kulcsa

![A Prowlarr, Sonarr, Radarr kártya a Lejátszó oldalon](../../images/hu/torznab.webp)

### Prowlarr

Ha Sonarrt és Radarrt is használsz, a legegyszerűbb egyszer a Prowlarrba felvenni:

1. Nyisd meg: **Indexers → Add Indexer**.
2. Válaszd a **Generic Torznab** típust.
3. A **URL** mezőbe illeszd be a **Torznab-cím** értékét, az **API Key** mezőbe pedig az **API-kulcsot**.
4. Kattints a **Test**, majd a **Save** gombra.

### Sonarr és Radarr közvetlenül

Prowlarr nélkül közvetlenül is felveheted őket:

1. Nyisd meg: **Settings → Indexers → +**.
2. A **Torrents** résznél válaszd a **Torznab → Custom** lehetőséget.
3. Add meg a **Torznab-cím** és az **API-kulcs** értékét.
4. Ellenőrizd a kategóriákat (Radarrnál `2000` – Movies, Sonarrnál `5000` – TV), majd kattints a **Test** és a **Save** gombra.

## Mire érdemes figyelni?

- **Korhatáros fiókkal nem működik:** olyan felhasználó kulcsát használd, akinek nincs [korhatár](../family/) beállítva, mert a Torznab-keresésnél nem szűrhető megbízhatóan a korhatár.
- **Keresés azonosítóval és névvel:** a HunSource támogatja a `search`, `tvsearch` és `movie` lekérdezéseket (`q`, `imdbid`, `tmdbid`, `tvdbid`, `season`, `ep` paraméterekkel). Ha az azonosítóval egyik trackeren sincs találat, cím szerint is keres, legfeljebb 20 másodpercig. Amit a tracker egy másik film vagy sorozat IMDb-azonosítójával tart nyilván, az kimarad.
- **Üres RSS-lista:** a keresőszó vagy azonosító nélküli, „legújabb feltöltések” (RSS) lekérdezés üres választ ad, mert a trackerek egységes friss listája itt nincs meg. Az automatikus és kézi keresés (cím vagy azonosító alapján) működik.
- **Ugyanazon a hálózaton (Dockerben):** ha a Prowlarr/Sonarr/Radarr is Dockerben fut, a `localhost` nem a HunSource-ra mutat: add meg a szerver hálózati IP-címét, vagy tedd őket közös Docker-hálózatba.

## Ha nem megy

- **Hibás hitelesítés (`100`):** ellenőrizd az **API-kulcsot**. Ha új címet kértél a **Lejátszó** oldalon, a kulcs is megváltozott, frissítsd a programban is.
- **Nem érhető el korhatárral (`102`):** korhatár nélküli felhasználó kulcsát add meg.
- **A teszt nem éri el a szervert:** nézd meg, hogy a Prowlarr/Sonarr/Radarr eléri-e a megadott IP-címet és portot (`7070` vagy HTTPS esetén `7443`).
- **Üres találati lista:** ellenőrizd a HunSource **Trackerek** oldalán, hogy be van-e állítva legalább egy működő trackerfiók.
