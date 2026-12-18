# HunSource - Nuvio

A self-hosted add-on for Nuvio and Stremio: it plays videos available through your own tracker accounts while they are still
downloading. The program itself speaks Hungarian. It is not affiliated with Nuvio or Stremio.

It is a rewrite of [StremHU Source](https://github.com/s4pp1/stremhu-source) with a structure that is easier to
extend. The original program, and the knowledge of how the trackers work, is the work of
[Sappi (s4pp1)](https://github.com/s4pp1).

> [!WARNING]
> Early stage, not ready for everyday use. What is missing: [docs/migration.md](docs/migration.md).

## Getting started

```sh
docker compose up -d --build
docker compose exec hunsource python -m hunsource add-tracker ncore USERNAME   # asks for the password
docker compose restart hunsource
docker compose exec hunsource python -m hunsource add-user NAME                # prints the add-on's address
```

Trackers: `bithumen`, `filelist`, `huntorrent`, `insane`, `iptorrents`, `majomparade`, `ncore`. If nCore asks for a code at
login, add `--2fa`, and enter the secret key you were given when you turned it on.

Add the printed address to the player as an add-on. It contains the user's key, so treat it like a password.

| Setting | Default | |
| :--- | :--- | :--- |
| `HUNSOURCE_PUBLIC_URL` | `http://127.0.0.1:7070` | the address where players reach the server |
| `HUNSOURCE_PORT` | `7070` | |
| `HUNSOURCE_DATA_DIR` | `data` (`/data` in Docker) | database, signing key, downloads |
| `HUNSOURCE_KEEP_DAYS` | `14` | unwatched torrents may be deleted after this many days; at least 3 |
| `HUNSOURCE_MAX_STORAGE_GB` | no limit | above this, torrents not watched for longer may be deleted earlier |
| `HUNSOURCE_BORROW_SUBTITLES` | `false` | offers the subtitle of another torrent if the watched one has none; that one has to be seeded too |
| `HUNSOURCE_TMDB_API_KEY` | none | a free key from [TMDb](https://www.themoviedb.org/settings/api); helps to find Hungarian shows |
| `HUNSOURCE_TORRENT_LISTEN` | `0.0.0.0:6881,[::]:6881` | where to accept peers |

Whatever you have watched keeps seeding after a restart. The program only deletes a torrent that has not been watched
for at least three days and that, according to the tracker, no longer has to be seeded. If a tracker does not provide
this information, nothing from that tracker is deleted.

The data folder also contains your tracker passwords: do not share it, and protect its backups as well.

## Development

You need [uv](https://docs.astral.sh/uv/) and Python; the first run downloads everything else.

```sh
python scripts/check.py
```

Read on: [guide](AGENTS.md), [architecture](docs/architecture.md), [decisions](docs/decisions.md).

## License

[GPL-3.0](LICENSE), like the original StremHU Source.
