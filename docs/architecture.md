# Felépítés

Egyetlen folyamat, egyetlen adatmappa, külső szolgáltatás nélkül. A cél, hogy egy változtatáshoz egy helyen
kelljen a kódhoz nyúlni.

```mermaid
flowchart TD
    main["__main__ · parancssor"] --> startup["startup · összeállítás"]
    startup --> adapters
    subgraph adapters["adapters · külvilág"]
        stremio["stremio"]
        media["media"]
    end
    adapters --> areas
    subgraph areas["areas · területek"]
        playback["playback · lejátszás"] --> retention["retention · megőrzés"]
        retention --> discovery["discovery · felfedezés"]
        discovery --> engine["engine · torrentmotor"]
        accounts["accounts · felhasználók"]
    end
    areas --> core["core · közös alap"]
```

Minden nyíl lefelé mutat. A sorrendet és a területek belső moduljainak védelmét az `import-linter` ellenőrzi; a
szabályok a `server/pyproject.toml` végén vannak.

| Réteg | Feladata | Mit nem tud |
| :--- | :--- | :--- |
| `adapters` | HTTP és a lejátszók formátumai | hogyan kell keresni vagy letölteni |
| `areas/playback` | aláírt link, kért tartomány | HTTP, libtorrent |
| `areas/discovery` | trackerek, névelemzés, rangsor, letöltött `.torrent` fájlok | hogyan jut el a találat a lejátszóig |
| `areas/retention` | mit néztek, meddig marad meg, mi törölhető | hogyan zajlik a letöltés vagy a törlés |
| `areas/engine` | letöltés, olvasás, seedelés; az egyetlen hely, ahol libtorrent van | honnan jött a torrent |
| `areas/accounts` | felhasználók és API-kulcsok | minden más |
| `core` | beállítás, adatbázis, gyorsítótár, hibák, napló | bármelyik terület |

## Egy kérés útja

**Streamlista** – `GET /api/{kulcs}/stremio/stream/{típus}/{azonosító}.json`

1. A `stremio` adapter értelmezi az azonosítót, és `MediaRequest` lesz belőle.
2. A `Discovery.find` minden trackeren egyszerre keres. A hibázó vagy lassú tracker csak a saját találatait
   veszíti el; a hibája a lista végén látszik.
3. Találatonként: `.torrent` letöltése (egyszer, utána az adatbázisból) → `select_file` → `describe`.
4. `merge_duplicates` → `rank`.
5. A `Playback.token` minden találathoz aláírt linket ad.

**Lejátszás** – `GET /api/{kulcs}/stream/{token}`

1. A `Playback.open` ellenőrzi a tokent és a tartományt. Hálózati forgalom ekkor még nincs.
2. A `Retention.watched` feljegyzi a nézést.
3. Az `Engine.read` felveszi a torrentet, és a lejátszás helye előtt 32 MiB-ot kér határidővel. Az ablak a
   lejátszással együtt halad; ha a lejátszó elmegy, a fel nem használt darabok kikerülnek a letöltésből.
4. Több néző azonos darabra egyetlen olvasáson osztozik.

## Egy torrent élete

```mermaid
stateDiagram-v2
    [*] --> Nézik: első olvasás
    Nézik --> Seedel: 60 másodperce nem olvassák
    Seedel --> Nézik: hiányzó részt olvasnak
    Seedel --> Seedel: újraindítás
    Seedel --> [*]: a retention szerint törölhető
```

A két állapot a kapcsolatokban különbözik: nézés közben a motor a seedereket is megtartja, seedeléskor csak a
letöltőket. A váltás újrafelvétellel történik, a meglévő darabok és a számlálók megmaradnak.

| Hely az adatmappában | Tartalma |
| :--- | :--- |
| `stremhu.db` | felhasználók, trackerfiókok, letöltött `.torrent` fájlok, nézések |
| `torrents/<azonosító>.resume` | egy torrent állapota; ebből folytatódik újraindítás után |
| `downloads/<azonosító>/` | egy torrent fájljai |

Az állapot az első olvasáskor, utána percenként és leálláskor mentődik. A takarítás az indulás után 10 perccel, majd
6 óránként fut.

## Tesztek

A `tests/swarm.py` valódi, helyi torrenthálózatot indít, a `tests/fake_ncore.py` a trackert helyettesíti. A teljes
utat így hálózat nélkül, bájtra pontosan lehet ellenőrizni.
