# Mi van kész, és mi hiányzik?

Összevetés a [StremHU Source forkjával](https://github.com/Levfero/stremhu-source-VibeCodedEdition) (`30f55760`).

> [!WARNING]
> Napi használatra még nem alkalmas: valódi trackerrel és lejátszóval senki nem próbálta.

## Kész

- nCore: belépés, munkamenet-megújítás, IMDb szerinti keresés, `.torrent` letöltése
- film és sorozat epizódja (évadcsomagból is), minőség és nyelv a névből, ismétlődések összevonása, rangsor
- Stremio-kiegészítő: manifest és streamlista
- lejátszás letöltés közben: Range, HEAD, szünet, tekerés, párhuzamos nézők
- seedelés folytatása újraindítás és összeomlás után
- takarítás az nCore hit and run listája, az utolsó nézés és a tárhelykorlát alapján
- felhasználók API-kulccsal, parancssorból

## Hiányzik, javasolt sorrendben

| # | Funkció | Terület | Megjegyzés |
| ---: | :--- | :--- | :--- |
| 1 | HTTPS | `startup` | a Stremio távoli címnél megköveteli; addig fordított proxy kell elé |
| 2 | Torrentforgalom VPN-en, kapcsolatvesztéskor leállással | `engine` | a letöltő címét addig a peerek látják |
| 3 | Többi tracker: Bithumen, FileList, HunTorrent, InsanE, IPTorrents, Majomparádé | `discovery/trackers` | trackerenként egy fájl |
| 4 | Feliratok a torrentből, ASS → WebVTT | új terület | |
| 5 | Más azonosítók (TMDb, TVDB, Kitsu, MAL), névszerinti keresés, abszolút epizódszámok | `discovery` | animékhez kell |
| 6 | Valós hang- és feliratsávok a tracker adatlapjáról | `discovery` | most csak a név és a kategória dönt |
| 7 | Webes felület: felhasználók, trackerek, torrentek, napló | `adapters` + React | |
| 8 | Felhasználónkénti beállítások (nyelv, felbontás, sorrend, kizárás) | `accounts` + `discovery/_steps.py` | |
| 9 | Előzmény, letöltött és utoljára használt torrent előresorolása | `playback` | |
| 10 | Következő epizód előtöltése | `playback` + `engine` | |
| 11 | Katalóguskeresés, Kodi, Torznab, párosítás | `adapters` | |
| 12 | Meglévő adatok átvétele a régi adatbázisból | parancssor | |

## Még nem próbált

- valódi nCore-fiók: belépés, keresés, és a hit and run lista felismerése
- hogyan számolja el az nCore a részben letöltött, újraindítás után folytatott seedelést
- valódi lejátszó (Stremio, Nuvio)
