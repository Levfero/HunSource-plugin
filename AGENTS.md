# Útmutató fejlesztőknek és AI-ügynököknek

Saját szerveren futó Stremio/Nuvio-kiegészítő, amely a felhasználó trackereiről letöltés közben játszik le
videót. A szerkezet leírása: [docs/architecture.md](docs/architecture.md), a döntések oka:
[docs/decisions.md](docs/decisions.md), ami még hiányzik: [docs/parity.md](docs/parity.md).

## Parancsok

```sh
python scripts/check.py                  # formázás, lint, típusok, modulhatárok, tesztek; ezt futtatja a CI is
cd server
uv run ruff format .                     # formázás javítása
uv run pytest tests/test_engine.py -k pause
uv run python -m stremhu serve           # http://127.0.0.1:7070
```

Kész az a változtatás, amelyre a `python scripts/check.py` hiba nélkül lefut.

## Hol a helye?

| Feladat | Hely |
| :--- | :--- |
| Új tracker | egy új fájl: `server/stremhu/areas/discovery/trackers/<név>.py`, minta: `ncore.py` |
| Keresés, szűrés, rangsor | új lépés a `discovery/_steps.py` fájlban, bekötve a `_service.py: find` függvénybe |
| Fájl- és torrentnevek értelmezése | `discovery/_names.py`, minden szabályhoz egy sor a `test_discovery_rules.py` táblájában |
| Letöltés, seedelés, peerek, darabok | `areas/engine` |
| Mi törölhető, és mikor | `areas/retention/_rules.py` |
| Új lejátszó vagy API | új adapter a `server/stremhu/adapters` mappában, bekötve a `startup.py` fájlban |
| Új beállítás | `core/config.py` |

## Szabályok

- A területek (`areas/*`) egymást csak az `__init__.py` fájlban exportált nevekkel használják. Az aláhúzással
  kezdődő modul a saját csomagjáé. Ezt az `import-linter` ellenőrzi; a szabályt ne lazítsd, a kódot tedd a helyére.
- Nincs modulszintű állapot. Minden objektum a `startup.py` fájlban jön létre, és paraméterként jut el a
  használójához.
- A területek nem ismerik a HTTP-t: `core/errors.py` szerinti hibát dobnak, a státuszkódot az
  `adapters/errors.py` adja.
- Hálózati várakozásnak mindig van időkorlátja, gyorsítótárnak mérethatára.
- Jelszó, süti, kulcs, token és letöltési cím nem kerülhet naplóba, hibaüzenetbe vagy `repr`-be.
- Hibajavításhoz előbb bukó teszt kell. A lejátszást valódi torrenttel teszteld (`tests/swarm.py`), ne a
  libtorrent helyettesítésével.
- Élő trackert teszt nem hívhat.
- Magyar kommentek: az okot írják le, ne azt, amit a kód is elmond. Új fogalomhoz egyszerű, bevett szót használj.

## Csapdák

- **A libtorrent a munkamenet bontásakor fogja a GIL-t.** Előtte szüneteltetni kell, és megvárni a trackerek
  válaszát (`Engine._say_goodbye`), különben az egész program megáll.
- **Kért darab nélküli torrent „csak feltöltőként” jelentkezik be**: a seederek bontják vele a kapcsolatot, és a
  libtorrent később sem próbálkozik újra náluk. Nézéshez ezért mindig az első *hiányzó* darabbal együtt kell
  felvenni (`Engine._add`), akkor is, ha addig seedelt (`Engine._readd`).
- **Törölni csak biztos tudás alapján szabad.** Ha egy tracker `owed_seeds` válasza nem egyértelmű, hibát kell
  dobnia, nem üres listát: az üres lista azt jelenti, hogy minden törölhető.
- **A `pop_alerts` felszabadítja a korábbi eseményeket.** Eseményre hivatkozást eltenni tilos, csak a belőle
  kimásolt adatot.
- **A trackerre bejelentkezés közvetlenül a HTTP-klienst használja**, nem a `_get` metódust: így a bejelentkező
  oldal sosem indít újabb bejelentkezést.
- **Tesztben a 0-s port nem használható**: Windowson a TCP-re kapott szám UDP-n foglalt lehet. Erre való a
  `tests/swarm.py: listen_address`.
- A lejátszási link formátuma (`playback/_links.py`) és az URL-ek alakja kifelé ígéret: a lejátszók elmentik őket.

## Git

Magyar, konvencionális commitüzenet (`feat:`, `fix:`, `docs:`, `test:`, `chore:`), egy commitban egy téma.
