<img src="web/public/logo.svg" alt="HunSource" width="440">

# HunSource - Nuvio

A self-hosted add-on for Nuvio and Stremio: it plays videos available through your own tracker accounts while they are still
downloading. The program itself speaks Hungarian. It is not affiliated with Nuvio or Stremio.

It is a rewrite of [StremHU Source](https://github.com/s4pp1/stremhu-source) with a structure that is easier to
extend. The original program, and the knowledge of how the trackers work, is the work of
[Sappi (s4pp1)](https://github.com/s4pp1).

> [!WARNING]
> Early stage, not ready for everyday use. What is missing: [docs/migration.md](docs/migration.md).

## Getting started

Put the address where your players reach the server into a file called `.env`, for example:

```sh
HUNSOURCE_PUBLIC_URL=http://192.168.1.10:7070
```

Then start it, and open that address in a browser:

```sh
docker compose up -d --build
```

1. Create the administrator. Do this right after the first start: until then, anybody who opens the page can do it.
2. Add your tracker accounts under *Trackerek*.
3. Copy the address of the add-on from *Lejátszó* into Nuvio or Stremio. It contains your key, so treat it like a password.

Other people get their own address, stream list and history under *Felhasználók*.

If you lose the password: `docker compose exec hunsource python -m hunsource reset-password NAME`

Everything else is set in the browser. These are only needed before the start:

| Setting | Default | |
| :--- | :--- | :--- |
| `HUNSOURCE_PUBLIC_URL` | `http://127.0.0.1:7070` | the address where players reach the server |
| `HUNSOURCE_PORT` | `7070` | |
| `HUNSOURCE_DATA_DIR` | `data` (`/data` in Docker) | database, signing key, downloads |
| `HUNSOURCE_TORRENT_LISTEN` | `0.0.0.0:6881,[::]:6881` | where to accept peers |

Whatever you have watched keeps seeding after a restart. The program only deletes a torrent that has not been watched
for at least three days and that, according to the tracker, no longer has to be seeded. If a tracker does not provide
this information, nothing from that tracker is deleted.

The data folder also contains your tracker passwords: do not share it, and protect its backups as well.

## Development

You need Python, [uv](https://docs.astral.sh/uv/) and [Node.js](https://nodejs.org/) 24.

```sh
cd web && npm ci && cd ..
python scripts/check.py
```

Read on: [guide](AGENTS.md), [architecture](docs/architecture.md), [decisions](docs/decisions.md).

## License

[GPL-3.0](LICENSE), like the original StremHU Source.
