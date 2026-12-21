---
title: Kodi
description: Mi az a Kodi, hogyan telepítsd a StremHU kiegészítőt, és hogyan párosítsd a HunSource-szal.
---

A [Kodi](https://kodi.tv/) ingyenes, nyílt forráskódú médialejátszó és médiaközpont tévére, számítógépre, telefonra és Raspberry Pi-re. A HunSource a **StremHU Kodi-kiegészítőjén** (`plugin.video.stremhu`) keresztül működik együtt vele.

Sem a Kodi, sem a StremHU Kodi-kiegészítő nem a mi programunk, ezért mindig a hivatalos forrásukból telepítsd őket.

## Hogyan működik?

A HunSource ugyanazt a Kodi-felületet és eszközpárosítást támogatja, mint a StremHU Source. A StremHU Kodi-kiegészítő az IMDb-azonosító alapján kéri le a találatokat a HunSource-tól, a saját felhasználói beállításaid (sorrend, szűrők, korhatár) szerint, és közvetlenül a szerverről játssza le a filmet.

A filmek és sorozatok böngészéséhez a Kodiban jellemzően egy metaadat-/katalógus-kiegészítőre is szükség van (például a **TMDb Helper** kiegészítőre), amelynek lejátszójaként használható a StremHU.

## A Kodi telepítése

| Eszköz | Honnan |
| :--- | :--- |
| Androidos telefon, tablet, Android TV, Google TV | [Google Play](https://play.google.com/store/apps/details?id=org.xbmc.kodi) vagy APK a [hivatalos oldalról](https://kodi.tv/download/) |
| Windows | Microsoft Store vagy telepítő a [hivatalos oldalról](https://kodi.tv/download/) |
| macOS | `.dmg` csomag a [hivatalos oldalról](https://kodi.tv/download/) |
| Linux | [Flathub](https://flathub.org/apps/tv.kodi.Kodi) (Flatpak) vagy a disztribúció saját csomagkezelője |
| Raspberry Pi, médiaboxok | LibreELEC vagy CoreELEC rendszerrel |
| iPhone, iPad | `.ipa` telepítéssel a [hivatalos oldalról](https://kodi.tv/download/) |

## A StremHU kiegészítő telepítése

1. A Kodiban engedélyezd az ismeretlen forrásokat: **Beállítások → Rendszer → Kiegészítők → Ismeretlen források**.
2. Adj hozzá új forrást: **Beállítások → Fájlkezelő → Forrás hozzáadása**.
3. Írd be címnek: `https://s4pp1.github.io/repository.stremhu/`, és nevezz el (például `StremHU`).
4. Lépj a **Kiegészítők → Telepítés zip-fájlból** menübe, válaszd ki a felvett forrást, és telepítsd a `repository.stremhu` fájlt.
5. Ezután válaszd a **Telepítés tárhelyről → StremHU Repository → Videó kiegészítők → StremHU** lehetőséget.

## Párosítás a HunSource-szal

Tévén nem kell begépelned az API-kulcsodat: egy négyjegyű kóddal kapcsolhatod össze a Kodit a HunSource-fiókoddal.

![Az Eszköz párosítása oldal a szerver címével és a kód mezővel](../../images/hu/device.webp)

1. Nyisd meg a HunSource kezelőoldalát a szerver hálózati címén, és lépj az **Eszköz párosítása** oldalra.
2. Másold ki **A szerver címe** mezőt (például `http://192.168.1.10:7070`), és add meg a StremHU Kodi-kiegészítő beállításaiban.
3. A Kodi megmutat egy **négyjegyű kódot** (és megadja a `/activate` címet, amely ugyanezt az oldalt nyitja meg).
4. A HunSource **Eszköz párosítása** oldalán írd be a számot a **Kód** mezőbe, majd kattints a **Párosítás** gombra.

Ezután a Kodi a bejelentkezett felhasználód nevében, az ő **Streamlista** beállításaival és esetleges [korhatárával](../family/) éri el a szervert.

## Ha nem megy

- **A Kodi nem éri el a szervert:** ellenőrizd, hogy ne `localhost` címet adj meg, hanem a szerver hálózati címét, és mindkét eszköz ugyanazon a hálózaton legyen. Otthonon kívülről nézd meg a [távoli elérést](../remote/).
- **Lejárt a kód:** a párosító kód rövid ideig érvényes. Kérj újat a kiegészítőben, és írd be rögtön.
- **Nincs találat egy filmhez:** nézd meg a [hibaelhárítást](../troubleshooting/#nincs-találat-egy-filmhez).
