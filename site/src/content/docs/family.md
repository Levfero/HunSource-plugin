---
title: Család és korhatár
description: Külön felhasználó mindenkinek, korhatár a gyereknek.
---

## Mindenkinek saját

A **Felhasználók** oldalon felvehetsz másokat. Mindenkinek saját címe, streamlistája és nézési előzménye van, a trackerfiókok közösek.

| | Mit tud |
| :--- | :--- |
| **Jelszó nélkül** | csak a saját címét használja a lejátszóban |
| **Jelszóval** | belép, és a saját streamlistáját állítja be |
| **Rendszergazda** | mindent lát és állít |

A legegyszerűbb: vedd fel jelszó nélkül, és másold a címét a lejátszójába. Ha a lejátszód több profilt kezel, profilonként más címet adhatsz meg.

## Korhatár

A felhasználó kártyáján választhatsz: 6, 12, 16 vagy 18 év. [TMDb-kulcs](../setup/#2-tmdb-kulcs) kell hozzá.

![Korhatár a Felhasználók oldalon](../../images/hu/users.webp)

- A **magyar besorolás** számít. Ha nincs, akkor a német, a holland, a francia, a brit, végül az amerikai.
- **Aminek nem ismert a besorolása, azt nem adja.** Ez főleg régi magyar filmeknél fordul elő.
- Név szerint keresni a trackereken ilyenkor nem lehet, mert egy torrent nevéből nem derül ki, kinek való.
- A felhasználó ezt nem tudja átállítani, akkor sem, ha van jelszava.

A lejátszó a tiltott filmek adatlapját ettől még megmutathatja. Ha ezt sem szeretnéd, a [katalógusban](../catalogue/#gyereknek) is állíts be korhatárt.

:::note
Amit a korhatár beállítása előtt már elindítottak, azt a lejátszó a megjegyzett linkkel még folytathatja.
:::

## Hányan nézhetik egyszerre?

Az **Egyszerre legfeljebb ennyi lejátszás** mezővel felhasználónként korlátozhatod. A szerver maga több lejátszást is bír, a korlát az internetkapcsolatod.

## Tárhelykeret

A **Felhasználók** és a **Lejátszó** oldalon mindig látszik, mennyi tárhelyet foglalnak az adott felhasználó torrentjei (**Foglalt tárhely**). A **Tárhelykeret (GiB)** mezővel megadhatod, hogy egy felhasználó legfeljebb mekkora helyet foglalhat el:

- **Teljes letöltésű trackernél** (vagy teljes letöltésre állított torrentnél) a teljes torrentméret számít bele, egyébként a ténylegesen letöltött rész.
- **Ami már le van töltve** (akár más felhasználó töltötte le), az nem terheli a keretet, és mindig lejátszható.
- Ha a maradék keretbe egy találat nem fér bele, a lejátszó elrejti, és egy ⚠️ sorban jelzi a maradék tárhelyet.
- Ha egy korlátos felhasználó torrentjeit a tracker szerint már nem kell seedelni, a napi takarítás a megszokott megőrzési idő kivárása nélkül felszabadítja a helyet.

## Engedélyezett trackerek

Alapból minden felhasználó az összes beállított trackert használja (**Minden beállított tracker**). Ha kikapcsolod, egyenként kijelölheted, mely trackerekről kereshet és tölthet le az adott felhasználó.
