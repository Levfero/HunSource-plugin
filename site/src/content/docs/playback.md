---
title: Lejátszás és előtöltés
description: Hogyan indul el a film letöltés közben, mit tölt le egy csomagból, hogyan működik az előtöltés és a Letöltve katalógus.
---

A HunSource nem alakítja át a videót: pontosan azt a fájlt küldi el a lejátszónak, amelyik a torrentben van, miközben a háttérben folyamatosan tölti le a következő darabokat.

## Letöltés közbeni lejátszás

Amikor a lejátszódban elindítasz egy találatot, a szerver nem várja meg a teljes letöltést:

1. Azonnal lekéri a videófájl elejét és a **fájl legvégét** is (sok lejátszó a fájl végéről olvassa be a tartalomjegyzéket, enélkül lassan indulna vagy nem engedne tekerni).
2. A lejátszási pozíció előtt mindig **32 MiB-nyi adatot** kér előre a torrenthálózatról.
3. Ha **előretekersz** például a 45. percre, a letöltési ablak azonnal oda ugrik, és onnan folytatja.
4. Ha **megállítod** vagy kilépsz, a szerver még 1 percig tartja a seeder-kapcsolatokat (hátha csak szüneteltetted), utána átvált tiszta seedelésre.

**Példa:** egy 25 GB-os 4K film jó seederszámmal 3–5 másodperc alatt elindul, akkor is, ha még csak pár tíz MB van belőle a lemezen.

## Csak a nézett rész letöltése

Alapértelmezés szerint a HunSource **csak azt az egy fájlt** tölti le egy torrentből, amelyiket elindítottad.

**Példa:** elindítod egy sorozat 2. évadának 5. részét egy 80 GB-os teljes évadcsomagból. A lemezen nem foglal el 80 GB-ot, csak azt a kb. 3,5 GB-os epizódot (és a hozzá tartozó magyar feliratot) tölti le.

Ez alól két kivétel van:
- **Trackerszabályzat:** bizonyos trackereknél (például a Majomparádén) a szabályzat megköveteli a teljes torrent letöltését. Ilyenkor a szerver automatikusan a teljes csomagot letölti.
- **Kézi választás:** a **Trackerek** oldalon trackerenként (**Mindig a teljes torrentet töltse le**), a **Torrentek** oldalon pedig egyedi torrentenként (**Teljes letöltés**) is bekapcsolhatod, például arányjavításhoz.

## Előtöltés a következő részhez

Sorozatnézés közben, amint az éppen nézett rész teljes egészében megérkezett a lemezre (és valóban nézed, nem csak belepillantottál), a szerver a háttérben automatikusan elkezdi letölteni **ugyanabból az évadcsomagból** a következő epizód elejét, végét és magyar feliratát.

- Nem terheli a lejátszást, mert csak az aktuális rész befejezése után indul.
- Soha nem nyit meg új, másik torrentet (nehogy felesleges seedelési kötelezettséget vállaljon).
- Amikor a lejátszód automatikusan átvált a következő részre, az azonnal, várakozás nélkül elindul.
- Alapból be van kapcsolva, de a **Streamlista → Előtöltés** résznél (**Következő epizód előtöltése**) felhasználónként kikapcsolható.

## Letöltöttségi jelzők a találatokon

A streamlistában mindig elöl jelenik meg, ami már megvan a szerveren — **akkor is, ha egy másik családtag töltötte le korábban**.

| Jelzés a kártyán | Mit jelent? |
| :--- | :--- |
| **⚡ Letöltve** | A teljes videófájl a lemezen van. Azonnal indul, nem igényel torrentforgalmat, és nem terheli a [tárhelykeretet](../family/#tárhelykeret). |
| **⬇️ 42%** | A videófájl meg van kezdve, jelenleg ennyi százaléka van a lemezen. |
| **🕒 Legutóbb használt** | Ebből a torrentből nézted az előző részt, így egy évadcsomagot könnyen ugyanabból a kiadásból tudsz folytatni. |

## „HunSource – Letöltve” katalógus

A HunSource két saját böngészhető sávot is ad Stremióban és Nuvióban (**HunSource – Letöltve** filmekhez és sorozatokhoz). Ebben megjelenik **az összes, a szerveren már letöltött vagy megkezdett film és sorozat**, a legutóbb nézettől visszafelé.

- **Mire jó?** Egy családtag rögtön látja, milyen filmek vannak már lent a szerveren — ezeket azonnal, tárhelykeret nélkül is meg tudja nézni.
- **Hol állítható?** Alapból ki van kapcsolva; a **Streamlista → Letöltött tartalmak** résznél kapcsolható be (**A letöltött és megkezdett tartalmak jelenjenek meg külön sávban**). Ha régebben vetted fel a kiegészítőt a lejátszóba, egyszer vedd fel újra, hogy az új sáv megjelenjen.
- **Korhatáros fióknál** biztonsági okból ez a sáv üres marad.

## Párhuzamos lejátszás és előzmények

Több eszközről is lehet egyszerre filmet nézni — akár ugyanazt a filmet két szobában párhuzamosan (ilyenkor a szerver egyszer tölti le a darabokat, és mindkét lejátszónak elküldi).

![Élő lejátszások és nézési előzmények a Lejátszások oldalon](../../images/hu/playbacks.webp)

A rendszergazda a **Lejátszások** oldalon élőben látja, ki mit néz éppen és hol tart a filmben, alatta pedig az elmúlt fél év nézési előzményeit (**Legutóbb** kártya). Az előzménylista kompakt, belső görgetésű, és fájlnévre/torrentre, felhasználóra vagy időszakra (utolsó 24 óra, 7 nap, 30 nap) is szűrhető. A lejátszási linkek nem járnak le, így a Nuvio és a Stremio *Folytatás* (*Continue Watching*) listája hetek múlva is működik.
