---
title: Felhasználók, korhatár és korlátok
description: Külön fiók minden családtagnak, korhatár gyereknek, párhuzamos lejátszás, tárhelykeret és engedélyezett trackerek.
---

## Mindenkinek saját

A **Felhasználók** oldalon felvehetsz másokat. Mindenkinek saját kiegészítő-címe, streamlistája és nézési előzménye van, a trackerfiókok pedig közösek.

| | Mit tud |
| :--- | :--- |
| **Jelszó nélkül** | csak a saját címét használja a lejátszóban |
| **Jelszóval** | belép, és a saját streamlistáját állítja be |
| **Rendszergazda** | mindent lát és állít |

**Példa:** ha a gyereknek vagy a szülőknek adsz hozzáférést, elég jelszó nélkül felvenni őket, és az ő kiegészítő-címüket bemásolni a tévéjükön vagy telefonjukon a lejátszóba. Ha egy lejátszó (például a Nuvio) több profilt kezel, profilonként külön cím adható meg.

A felhasználók kártyái alapból csukva vannak: a név mellett az látszik, mikor nézett az illető utoljára valamit (**Utoljára aktív**). Kattints a sorára, és megjelenik a kiegészítője címe és minden beállítása.

## Korhatár

A felhasználó kártyáját kinyitva választhatsz: `6`, `12`, `16` vagy `18` év. [TMDb-kulcs](../setup/#2-tmdb-kulcs) kell hozzá.

![Korhatár, tárhelykeret és engedélyezett trackerek a Felhasználók oldalon](../../images/hu/users.webp)

- A **magyar besorolás** számít. Ha nincs, akkor a német, a holland, a franciát, a britet, végül az amerikait veszi alapul.
- **Aminek nem ismert a besorolása, azt nem adja.** Ez főleg régi vagy ritka filmeknél fordul elő.
- Név szerint keresni a trackereken, a *HunSource – Letöltve* katalógust böngészni és a Torznabot használni ilyenkor nem lehet, mert egy torrent nevéből nem derül ki biztosan a korhatár.
- A felhasználó ezt nem tudja átállítani, akkor sem, ha van jelszava.

A lejátszó a tiltott filmek adatlapját ettől még megmutathatja (csak nem kap hozzájuk lejátszható forrást). Ha azt sem szeretnéd, hogy megjelenjenek, a [katalógusban](../catalogue/#gyereknek) is állíts be korhatárt.

:::note
Amit a korhatár beállítása előtt már elindítottak, azt a lejátszó a megjegyzett linkkel még folytathatja.
:::

## Hányan nézhetik egyszerre?

Az **Egyszerre legfeljebb ennyi lejátszás** mezővel felhasználónként korlátozhatod, hány videót indíthat el párhuzamosan.

**Példa:** ha `1` vagy `2` értéket adsz meg egy vendégfelhasználónak, nem tudja egyszerre több eszközről leterhelni a szerver feltöltési vagy letöltési sávszélességét.

## Tárhelykeret

A **Felhasználók** és a **Lejátszó** oldalon mindig látszik, mennyi tárhelyet foglalnak az adott felhasználó torrentjei (**Foglalt tárhely**) — akkor is, ha nincs keret beállítva. A **Tárhelykeret (GiB)** mezővel megadhatod, legfeljebb mekkora helyet foglalhat el egy felhasználó:

- **Teljes letöltésű trackernél** (vagy teljes letöltésre állított torrentnél) a teljes torrentméret számít bele, egyébként a ténylegesen letöltött rész.
- **Ami már le van töltve** (akár más felhasználó töltötte le), az **0 GiB**-ot foglal a keretből, és betelt kerettel is bármikor lejátszható.
- A keretbe nem férő találatokat a lejátszó elrejti, és egy `⚠️` sorban kiírja a maradék keretet (egyébként pedig a lista alján lévő **💾 HunSource** kártyán mindig látszik a fennmaradó keret).
- Ha egy korlátos felhasználó torrentjét a tracker szerint már nem kell seedelni, a napi (vagy kézi) takarítás a megszokott megőrzési idő kivárása nélkül törli, hogy hamar felszabaduljon a kerete. Ha közben valaki más épp nézi, a szerver megvárja, amíg befejezi, és utána törli.

**Példa:** Béla kerete `50` GiB. Ha egy részleges letöltésű trackeren elindít egy 4 GB-os sorozatrészt egy 80 GB-os csomagból, csak 4 GB számít bele. Ha viszont egy teljes letöltést kérő trackeren elindít egy 40 GB-os csomagot, rögtön 40 GB foglalódik a keretéből — így 10 GB marad neki, és a 10 GB-nál nagyobb új filmek rejtve lesznek, amíg egy régi le nem törlődik.

## Engedélyezett trackerek

Alapból minden felhasználó az összes beállított trackert használja (**Minden beállított tracker**). Ha kikapcsolod, egyenként kijelölheted, mely trackerekről kereshet és tölthet le az adott felhasználó.

**Példa:** ha egy különösen szigorú arány- vagy seed-szabályzatú trackert csak magadnak szeretnél megtartani, a többi családtagnál egyszerűen vedd ki mellőle a pipát. A tiltás minden felületre érvényes (Stremio, Nuvio, Kodi, katalógus, lejátszás, feliratok és Torznab is), és a forráslista alján lévő állapotkártyán sem jelenik meg nekik a letiltott tracker.

Ha van [TorBox](../torbox/#felhasználó-tracker-nélkül) a szerveren, a letiltott trackerek találataiból is megkapja azt, ami a TorBoxon már megvan. Ezekhez nem indul letöltés, és felhasználónként kikapcsolható.
