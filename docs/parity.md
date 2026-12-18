# Mi van kész, és mi hiányzik?

Összevetés a [StremHU Source forkjával](https://github.com/Levfero/stremhu-source-VibeCodedEdition) (`30f55760`).

> [!WARNING]
> Napi használatra még nem alkalmas. A seedelés az újraindítás után nem folytatódik, ami a zárt trackereken
> szabálysértéshez (hit and run) vezethet.

## Kész

- nCore: belépés, munkamenet-megújítás, IMDb szerinti keresés, `.torrent` letöltése
- film és sorozat epizódja (évadcsomagból is), minőség és nyelv a névből, ismétlődések összevonása, rangsor
- Stremio-kiegészítő: manifest és streamlista
- lejátszás letöltés közben: Range, HEAD, szünet, tekerés, párhuzamos nézők
- felhasználók API-kulccsal, parancssorból

## Hiányzik, javasolt sorrendben

| # | Funkció | Terület | Megjegyzés |
| ---: | :--- | :--- | :--- |
| 1 | Seedelés folytatása újraindítás után, seedelési szabályok, tárhely felszabadítása | `engine` + új szabálymodul | e nélkül valódi fiókkal ne használd |
| 2 | HTTPS | `startup` | a Stremio távoli címnél megköveteli; addig fordított proxy kell elé |
| 3 | Torrentforgalom VPN-en, kapcsolatvesztéskor leállással | `engine` | a letöltő címét addig a peerek látják |
| 4 | Többi tracker: Bithumen, FileList, HunTorrent, InsanE, IPTorrents, Majomparádé | `discovery/trackers` | trackerenként egy fájl |
| 5 | Feliratok a torrentből, ASS → WebVTT | új terület | |
| 6 | Más azonosítók (TMDb, TVDB, Kitsu, MAL), névszerinti keresés, abszolút epizódszámok | `discovery` | animékhez kell |
| 7 | Valós hang- és feliratsávok a tracker adatlapjáról | `discovery` | most csak a név és a kategória dönt |
| 8 | Webes felület: felhasználók, trackerek, torrentek, napló | `adapters` + React | |
| 9 | Felhasználónkénti beállítások (nyelv, felbontás, sorrend, kizárás) | `accounts` + `discovery/_steps.py` | |
| 10 | Előzmény, letöltött és utoljára használt torrent előresorolása | `playback` | |
| 11 | Következő epizód előtöltése | `playback` + `engine` | |
| 12 | Katalóguskeresés, Kodi, Torznab, párosítás | `adapters` | |
| 13 | Meglévő adatok átvétele a régi adatbázisból | parancssor | |

## Még nem próbált

- valódi nCore-fiók (a tesztek a tracker helyettesítőjét használják)
- valódi lejátszó (Stremio, Nuvio)
