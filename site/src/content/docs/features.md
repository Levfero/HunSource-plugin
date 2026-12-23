---
title: Mit tud a HunSource?
description: A HunSource funkciói részletesen, a kereséstől a seedelésig.
---

:::tip[Próbáld ki telepítés nélkül!]
Az [interaktív bemutató felületen](/HunSource-plugin/demo/?lang=hu) végigkattinthatod a teljes adminfelületet mintaadatokkal (semmi nem mentődik el).
:::

## Lejátszás letöltés közben

- **Pár másodperc után indul.** Nem kell megvárni a letöltést: mindig az a rész jön le először, amelyiket éppen nézed.
- **Tekerhetsz és szüneteltethetsz.** Ha előretekersz, a letöltés onnan folytatódik.
- **Csak azt tölti le, amit nézel.** Egy évadcsomagból csak a kiválasztott részt. Ha az egész kell, azt is kérheted, trackerenként vagy torrentenként.
- **Előre készül a következő részre.** Ha egy epizód letöltődött, ugyanabból a csomagból már jön a következő eleje és a felirata.
- **Nem alakít át semmit.** Az eredeti fájlt kapod, veszteség nélkül. Ezért fut el egy Raspberry Pi-n is.
- **Többen is nézhetitek** egyszerre, akár ugyanazt a filmet.

Részletesen, példákkal: [Lejátszás és előtöltés](../playback/).

## Keresés a trackereken

- **Hét tracker:** nCore, HunTorrent, Majomparádé, BitHUmen, iNSANE, FileList és IPTorrents, a saját fiókoddal.
- **Egyszerre keres mindegyiken.** Ha ugyanaz a torrent több helyen is fent van, egy találat lesz belőle, összeadott seederszámmal. Ha az egyik tracker lassú vagy áll, a többi találatát akkor is megkapod.
- **Filmek, sorozatok, animék, sportközvetítések.** Az IMDb, TMDb, TVDB, Kitsu és MyAnimeList azonosítóit is érti. Megtalálja az epizódot akkor is, ha a sorozat elejétől számozzák (animék), ha 4 jegyű évszám az évad (akkor is, ha a katalógus 77. évadnak hívja 2026-ot), vagy ha dátummal (`2026.12.06`) illetve fordulószámmal (`R23`, Forma 1) töltötték fel.
- **Név szerint is keres,** ha az azonosító alapján nincs találat, vagy ha a lejátszód keresőjébe írsz.
- **Felismeri a minőséget:** felbontás, forrás, HDR és Dolby Vision, kódolás, hangformátum és nyelv. Az nCore-nál a torrent adatlapjáról olvassa ki a hangsávok és a feliratok nyelvét.

## Streamlista, ahogy te szereted

- **Saját sorrend:** seederek száma, nyelv, felbontás, forrás, HDR, hangformátum vagy tracker szerint.
- **Elrejtheted, ami nem kell:** CAM, 3D, HDR, AV1 vagy x265, túl nagy fájlok, kevés seeder.
- **Felbontásonként csak a legjobbak,** ha túl hosszú a lista.
- **Ami már megvan, az elöl áll,** és a megkezdett fájloknál a letöltöttségi százalék is látszik. Utána az, amit legutóbb néztél, így a sorozatot ugyanabból a csomagból folytatod.
- **Külön „HunSource – Letöltve” sáv** a lejátszóban a szerveren lévő letöltött és megkezdett filmekkel, sorozatokkal.
- **Saját kinézet:** négy kész kártya (**Alap**, **Tömör**, **Klasszikus**, **Mozi**), vagy saját sablon élő előnézettel. Az AIOStreams sablonjait is ismeri.

Ezeket mindenki magának állítja be a [Streamlista](../usage/#a-streamlista) oldalon. Részletesen, példákkal: [Keresés, streamlista és sablonok](../stream-list/).

## Magyar feliratok

- **A torrent magyar feliratai megjelennek a lejátszóban,** a megfelelő részhez párosítva.
- **A régi kódolású feliratokat kijavítja,** így nem lesz hibás az ő és az ű.
- **A formázott (ASS) feliratokat** eredetiben és egyszerűsítve is felkínálja, azoknak a lejátszóknak, amelyek nem ismerik.
- **Kölcsönözhet másik torrentből,** ha a nézettben nincs magyar felirat. Ez alapból ki van kapcsolva, mert elcsúszhat a képhez képest.

Részletesen: [Magyar feliratok](../subtitles/).

## Seedelés és tárhely

- **Magától seedel tovább,** újraindítás után is.
- **Figyeli a hit and run listát.** Amit a tracker szerint még seedelned kell, azt magától nem törli. Ha a tracker nem ad választ, inkább semmit sem töröl onnan.
- **Naponta takarít,** az általad választott órában. Megadhatod, hány napig maradjon meg egy film, és legfeljebb mennyi helyet foglaljon.
- **Átlátható a [Torrentek](../usage/#torrentek) oldal:** mennyi van meg, mennyit töltöttél vissza, meddig kell még seedelni, és mikor törlődik. Több száz torrentnél is kereshető és rendezhető.
- **Sebességkorlát** a le- és feltöltésre, hogy ne vegye el a többiek elől a hálózatot.

Részletesen, példákkal: [Seedelés, tárhely és takarítás](../storage-seeding/).

## TorBox

- **Ha előfizetsz a TorBoxra,** a náluk már meglévő torrentek onnan indulnak, a szervered tárhelye nélkül.
- **Az újakat fel is tölti hozzájuk,** hogy legközelebb onnan indulhassanak. Ez trackerenként kikapcsolható.

Részletesen, a kockázatokkal együtt: [TorBox](../torbox/).

## Család

- **Külön felhasználó mindenkinek,** saját címmel, streamlistával és előzménnyel.
- **[Korhatár](../family/) gyereknek:** 6, 12, 16 vagy 18 év, a magyar besorolás szerint. Aminek nem ismert a besorolása, azt nem adja.
- **Látszik, ki mit néz** (élőben és az elmúlt fél év kereshető, szűrhető előzményeiben), korlátozhatod, hány lejátszás mehet egyszerre, beállíthatsz felhasználónkénti **tárhelykeretet** és **engedélyezett trackereket** is.

Részletesen, példákkal: [Felhasználók, korhatár és korlátok](../family/).

## Biztonság

- **[HTTPS](../https-vpn/) egy kattintással** az otthoni hálózaton, vagy ingyenes saját névvel, magától megújuló tanúsítvánnyal.
- **WireGuard-VPN a torrentekhez.** Ha megszakad, a torrentek megállnak, és nem folytatják a saját IP-címeddel. Több szervert is megadhatsz tartaléknak, és egy gombbal ellenőrizheted, hogy működik-e.
- **Nálad marad minden.** A jelszavaid a saját szervereden vannak, a program nem küld statisztikát.
- **Napi [biztonsági mentés](../usage/#biztonsági-mentés),** és minden olyan frissítés előtt is, amely átalakítja az adatbázist.

## Kényelem

- **Minden böngészőből állítható,** gépről és telefonról is, magyarul vagy angolul. A beállítások újraindítás nélkül érvénybe lépnek.
- **Részletes napló,** kereséssel és letöltéssel, jelszavak és kulcsok nélkül.
- **Segít a puli:** a kérdőjelekre kattintva elmagyarázza a beállításokat.

## Mivel működik együtt?

| Program | Hogyan |
| :--- | :--- |
| [Nuvio](../nuvio/) és [Stremio](../stremio/) | kiegészítőként |
| [Kodi](../kodi/) | a StremHU Kodi-kiegészítőjével, párosító kóddal |
| [Prowlarr, Sonarr, Radarr](../torznab/) | Torznab-indexerként |
| StremHU Source | a [beállításaid, a fiókjaid és a letöltéseid átvihetők](../switching/) (eredeti verzióról és forkról is) |

## Amit nem tud

- **Nem ad katalógust, borítót és leírást.** Ehhez [AIOMetadata](../catalogue/) vagy hasonló kiegészítő kell.
- **Nem alakít át videót.** Ha a tévéd nem ismeri a formátumot, másik változatot kell választanod.
- **Nem ad trackerfiókot.** Csak azzal dolgozik, ami neked már van.

Jöhet a [telepítés](../install/)?
