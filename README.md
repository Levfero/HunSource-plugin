# StremHU Next

Saját szerveren futó kiegészítő a Stremióhoz és a Nuvióhoz: a saját trackerfiókjaidon elérhető videókat játssza
le, letöltés közben.

A [StremHU Source](https://github.com/s4pp1/stremhu-source) újraírása, könnyebben bővíthető szerkezettel. Az eredeti
program és a trackerek működésének ismerete [Sappi (s4pp1)](https://github.com/s4pp1) munkája.

> [!WARNING]
> Korai állapot, napi használatra még nem alkalmas. Ami hiányzik: [docs/parity.md](docs/parity.md).

## Indítás

```sh
docker compose up -d --build
docker compose exec stremhu python -m stremhu add-tracker ncore FELHASZNÁLÓNÉV   # a jelszót bekéri
docker compose restart stremhu
docker compose exec stremhu python -m stremhu add-user NÉV                       # kiírja a kiegészítő címét
```

A kiírt címet kell a lejátszóban kiegészítőként felvenni. A cím tartalmazza a felhasználó kulcsát, ezért bánj vele
úgy, mint egy jelszóval.

| Beállítás | Alapérték | |
| :--- | :--- | :--- |
| `STREMHU_PUBLIC_URL` | `http://127.0.0.1:7070` | ezen a címen érik el a lejátszók a szervert |
| `STREMHU_PORT` | `7070` | |
| `STREMHU_DATA_DIR` | `data` (Dockerben `/data`) | adatbázis, aláírókulcs, letöltések |
| `STREMHU_TORRENT_LISTEN` | `0.0.0.0:6881,[::]:6881` | ezen a porton várja a peereket |

Az adatmappa a trackerek jelszavát is tartalmazza: ne oszd meg, és a mentését is védd.

## Fejlesztés

[uv](https://docs.astral.sh/uv/) és Python kell hozzá; a többit az első futás letölti.

```sh
python scripts/check.py
```

Tovább: [útmutató](AGENTS.md), [felépítés](docs/architecture.md), [döntések](docs/decisions.md).

## Licenc

[GPL-3.0](LICENSE), ahogy az eredeti StremHU Source.
