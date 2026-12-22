---
title: Magyar feliratok
description: Hogyan párosítja, javítja és alakítja át a HunSource a magyar feliratokat, és mikor érdemes másik torrentből kölcsönözni.
---

A HunSource nem csak a videófájlt szolgálja ki: a torrentben található különálló magyar feliratfájlokat (`.srt`, `.ass`, `.ssa`, `.vtt`) is automatikusan felkínálja a lejátszónak.

## Hogyan működnek a feliratok?

- **Epizódhoz párosítva:** egy teljes évadcsomagban a szerver felismeri, melyik feliratfájl tartozik pontosan az elindított epizódhoz, és csak azt ajánlja fel (fájlnév vagy évad/rész egyezés alapján).
- **Csak a nézett torrentből:** ha a lejátszód külön kérdezi le a feliratokat, a HunSource tudja, éppen melyik torrentet nézed, így nem keveri össze más kiadások csúszó felirataival.
- **Jelölés a menüben:** a torrent saját feliratai **Mellékelt** (*Included*) néven jelennek meg a lejátszó feliratmenüjében. A *forced* (csak idegen nyelvű feliratokat/táblákat fordító) feliratok külön jelölést kapnak.

## Karakterkódolás javítása

Sok régebbi magyar `.srt` felirat még régi Windows-kódolással (`CP1250`) vagy UTF-16-tal készült, amelyeken a tévék és telefonok az `ő` és `ű` betűket hibásan (`õ`, `û` vagy kérdőjelként) jelenítik meg.

A HunSource kiszolgálás közben automatikusan felismeri és **UTF-8-ra javítja** a kódolást, így az ékezetek minden lejátszón helyesen jelennek meg — beállítás nem kell hozzá.

## Formázott (ASS) feliratok

Az animéknél gyakori `.ass` és `.ssa` feliratok színeket, betűtípusokat és a képernyőn elhelyezett táblafordításokat is tartalmaznak, de nem minden lejátszó támogatja őket.

- A HunSource **két változatban** kínálja fel őket: eredeti formázott `.ass`-ként és menet közben **WebVTT-re konvertálva** *(konvertált)*.
- **Nuvióban** a formázott változat kerül előre, kivéve ha a fájl 16 MB-nál nagyobb (a sok animált táblát tartalmazó, több tíz megabájtos fájlok megakaszthatják a telefonokat és tévéket — ilyenkor automatikusan a könnyű WebVTT lesz az első).
- Az átalakított változatban **a dalok szövege is rendes sorokban jelenik meg**, akkor is, ha az eredetiben szótagonként animált.
- Az átalakítás közben nem foglalja le a szervert: más nézők lejátszását nem akasztja meg.

## Felirat kölcsönzése másik torrentből

Ha egy külföldi (pl. csak angol hangos) kiadásban nincs külön magyar feliratfájl, a HunSource fel tudja kínálni egy **másik torrent** magyar feliratát is ugyanehhez a filmhez vagy részhez (**Másik forrásból – nCore** jelzéssel).

![Felirat kölcsönzésének beállítása a Streamlista oldalon](../../images/hu/subtitles.webp)

- **Hol állítható?** **Streamlista → Feliratok → Magyar felirat másik torrentből, ha a nézettben nincs**. Alapból ki van kapcsolva.
- **Mire figyelj?**
  - Csak akkor tölti le a másik torrent feliratfájlját, amikor a lejátszó kéri: ha kiválasztod, vagy ha a lejátszó magától választ feliratot.
  - A tévés (webOS, Tizen) Nuvio a lista **összes** forrásának feliratát összeszedi, ha a nézettben nincs. Kikapcsolt kölcsönzésnél a HunSource ezeket nem adja ki, így nem indulnak el maguktól más torrentek.
  - Mivel másik kiadáshoz készült, **elcsúszhat** a képhez képest (a lejátszó felirat-eltolás funkciójával korrigálható).
  - Azt a másik torrentet is seedelni kell utána, ezért olyan trackerekről, ahol a teljes torrentet kötelező letölteni, a HunSource sosem kölcsönöz feliratot (nehogy egy 100 KB-os felirat miatt 20 GB-ot kelljen letölteni).
