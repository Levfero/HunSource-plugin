---
title: Keresés, streamlista és sablonok
description: Hogyan keres a HunSource több trackeren egyszerre, hogyan állítsd be a sorrendet, a szűrőket, a kártyasablonokat és a tárhelykártyát.
---

A **Streamlista** oldalon minden felhasználó a saját ízlése és eszköze (tévé, telefon, internetsebesség) szerint szabhatja testre, milyen találatokat lásson és milyen kinézettel.

## Hogyan keres a HunSource?

Amikor megnyitsz egy filmet, sorozatot vagy animét a lejátszódban:

1. A HunSource azonosítja a címet (**IMDb**, **TMDb**, **TVDB**, **Kitsu** és **MyAnimeList** azonosítókat is ért; animéknél a sorozat elejétől futó epizódszámozást is feloldja).
2. **Egyszerre keres** minden beállított (és a felhasználónak engedélyezett) trackeren. Ha az egyik lassú vagy nem elérhető, a többi találatát akkor is megkapod.
3. Ha azonosítóra nincs találat, automatikusan **név szerint is** megkeresi (csak olyan torrenteket elfogadva, amelyek neve tényleg erről a címről szól: a *Dexter* helyett nem kapod a *Dexter: Original Sin* részeit, az *It* helyett pedig az *It Comes at Night* című filmet).
4. Az azonos torrenteket több trackerről **egyetlen találatba vonja össze**, összeadott seederszámmal.
5. Az nCore-nál a torrent **adatlapjáról** kiolvassa a pontos hangsáv- és feliratnyelveket, és elmenti őket (legközelebb már azonnal tudja).

Ábrákkal, katalógusonként: [Hogyan működik?](../how-it-works/)

## Sorrend és szűrők

A lista tetején mindig a már letöltött (`⚡`), utána a legutóbb nézett (`🕒`) és megkezdett (`⬇️`) találatok állnak. A többit a **Streamlista → Sorrend** lista rendezi fentről lefelé — az elemeket egérrel is húzhatod, vagy a nyilakkal mozgathatod.

![Sorrend, szűrők és élő kártya-előnézet a Streamlista oldalon](../../images/hu/list.webp)

### Gyakori beállítási példák

- **„Mindig a leggyorsabban induljon” (alapbeállítás):** `Seederek száma` elöl. Mivel két torrentnek ritkán pontosan ugyanannyi a seedere, ilyenkor szinte mindig a legjobban seedelt nyer. Ha használsz [TorBoxot](../torbox/), a náluk meglévő torrentek kerülnek legelőre, mert azok azonnal indulnak.
- **„A TorBoxon meglévő legyen elöl, azon belül a magyar”:** tedd az élre a `Megvan a TorBoxon` szempontot, utána `A hang nyelve`.
- **„Magyar hang legyen az első, azon belül a legjobb kép”:** tedd az élre `A hang nyelve` szempontot (alatta a `Magyar` legyen első), utána `Felbontás`, végül `Seederek száma`. Így egy magyar 1080p megelőzi az angol 4K-t.
- **„Túl hosszú a lista tévén”:** a **Felbontás** kártyán kapcsold be a **Felbontásonként csak a legjobbak** opciót `2` vagy `3` értékkel — így például 4K-ból és 1080p-ből is csak a legjobb 2–3 marad.

### Mit érdemes elrejteni?

Az **Ezeket ne mutassa** kártyán kiszűrheted, amire nincs szükséged, vagy amit a tévéd nem bír:

| Szűrő | Mikor kapcsold be? |
| :--- | :--- |
| **HDR és Dolby Vision** | Régebbi tévén/monitoron, ahol a HDR fakó vagy lilás képet ad. |
| **3D** | Sima tévén/telefonon kettőzött vagy összenyomott lenne a kép. |
| **Forrás: CAM, Remux** | Ha nem kérsz mozis felvételt (`CAM`), vagy túl nagyok a tömörítetlen lemezmásolatok (`Remux`, 50–80 GB). |
| **Kódolás: AV1, x265** | Régebbi tévéken vagy gyengébb médiaboxon, ha akadozik a lejátszás vagy fekete a kép hanggal. |
| **Ennél nagyobb fájl (GiB)** | Lassabb internetnél vagy kis tárhelynél (pl. `15` GiB fölött ne mutasson semmit). |
| **Ennél kevesebb seeder** | Ha csak biztosan jól induló torrenteket szeretnél (pl. legalább `3` seeder). Ami megvan a TorBoxon, azt nem rejti el. |

## Kártyasablonok és AIOStreams

A **Streamlista → A találatok kinézete** résznél négy kész kártya (**Alap**, **Tömör**, **Klasszikus**, **Mozi**) közül választhatsz, élő előnézettel. Az **Alap** kártya színes felbontás-jelölőkkel (`🟣 4K`, `🔵 Full HD`, `🟢 HD`, `🟡 SD`), kiemelt „Legutóbb használt” sorral, elválasztó vonallal és részletes adatokkal jelenik meg.

Ha **Egyéni** kinézetet választasz, saját sablont írhatsz — pontosan az **AIOStreams** sablonnyelvén, így az ott mentett `.json` sablonfájlok is betölthetők a **Betöltés fájlból** gombbal.

**Példa saját sablonrészletre:**
- `{stream.resolution}` → `2160p`
- `{? · {stream.encode}?}` → csak akkor írja ki a pöttyöt és a kódolást, ha ismert (pl. ` · x265`)
- `{service.cached["⚡ {text.downloaded}"||"{?⬇️ {stream.downloadProgress}?}"]}` → `⚡ Letöltve` ha kész, `⬇️ 42%` ha megkezdett, és üres ha még nincs elkezdve.

A szerkesztő alatti **Beszúrható adatok** listából egy kattintással beillesztheted bármelyik mezőt, és hibás sablont nem enged elmenteni, így elrontani sem tudod.

## Keresés név szerint a lejátszóból

Ha olyan filmet, magyar műsort vagy csomagot keresel, amelyet a katalógusok (Cinemeta / AIOMetadata) nem ismernek, írd be a címét a lejátszód keresőjébe: a HunSource közvetlenül a trackereiden is rákeres, és a találatokat **HunSource** sávként megmutatja (évadcsomagnál külön kiválasztható epizódokkal).

- **Beállítás:** **Streamlista → Keresés a lejátszóból**.
- A név szerint választott torrenteknél a streamlista szűrői nem rejtik el a fájlt (hiszen kifejezetten arra kattintottál).
- Korhatáros fióknál ez a keresés ki van kapcsolva.

## Tárhely és trackerek állapota a forráslistában

A forráslista legvégén alapból megjelenik egy **💾 HunSource** információs kártya:

- **Vizuális sáv és százalék** (`▓▓▓░░░░░░░ 32%`), alatta a foglalt, az összes és a szabad hely.
- **Tárhelykerettel rendelkező felhasználónál** ez a saját kerete.
- **Korlát nélküli felhasználónál** a szerver globális tárhelykorlátja, ha pedig az sincs, akkor a lemez: a letöltött torrentek és a szabad hely együtt a 100%.
- **Alatta a beállított trackerek állapota:** `🟢` ha rendben válaszol, `🔴` ha hibát jelzett (csak a beállított és a felhasználónak engedélyezett trackerek jelennek meg).

Ha nincs szükséged erre a kártyára, a **Streamlista → Letöltött tartalmak → Tárhely kijelzése a forráslistában** kapcsolóval kikapcsolhatod.

![Feliratok, keresés a lejátszóból, Letöltött tartalmak és tárhely kijelzése a Streamlista oldalon](../../images/hu/subtitles.webp)

## Nyelv beállítása

A **Streamlista → Nyelv** résznél állítható be, hogy a lejátszóban megjelenő HunSource-szövegek (pl. *Letöltve*, *Magyar felirat*, hibaüzenetek) magyarul vagy angolul jelenjenek meg. Ez független a filmek hangnyelvétől.
