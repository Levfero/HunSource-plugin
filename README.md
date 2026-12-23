<img src="web/public/logo.svg" alt="HunSource" width="440">

# HunSource-plugin

[![User Guide (Magyar)](https://img.shields.io/badge/%C3%9Atmutat%C3%B3-Magyar-2563eb?style=for-the-badge)](https://levfero.github.io/HunSource-plugin/)
[![User Guide (English)](https://img.shields.io/badge/User_Guide-English-0f766e?style=for-the-badge)](https://levfero.github.io/HunSource-plugin/en/)
[![Interactive Demo](https://img.shields.io/badge/Interactive_Demo-Try_it_online-7c3aed?style=for-the-badge)](https://levfero.github.io/HunSource-plugin/demo/)

> [!TIP]
> **Documentation & Live Demo Website:**
> - **User guide (Magyar):** [levfero.github.io/HunSource-plugin](https://levfero.github.io/HunSource-plugin/) — installation (Linux, Raspberry Pi, NAS, Windows), features, integrations (Nuvio, Stremio, Kodi, Prowlarr/Sonarr/Radarr) and troubleshooting.
> - **User guide (English):** [levfero.github.io/HunSource-plugin/en](https://levfero.github.io/HunSource-plugin/en/)
> - **Interactive admin demo (no install needed):** [Magyarul](https://levfero.github.io/HunSource-plugin/demo/) | [In English](https://levfero.github.io/HunSource-plugin/demo/?lang=en)

A self-hosted add-on for Nuvio and Stremio: it plays videos available through your own tracker accounts while they are still
downloading. The program speaks Hungarian by default, and English. It is not affiliated with Nuvio or Stremio.

With a [TorBox](https://levfero.github.io/HunSource-plugin/en/torbox/) subscription, torrents that TorBox already has start from there at once.

It is made for a small Linux server that is always on, such as a Raspberry Pi or a NAS, and runs on Windows too. It needs Docker.

It is a rewrite of [StremHU Source](https://github.com/s4pp1/stremhu-source) with a structure that is easier to
extend. The original program, and the knowledge of how the trackers work, is the work of
[Sappi (s4pp1)](https://github.com/s4pp1), and of its contributors. In between there was a
[fork](https://github.com/Levfero/stremhu-source-VibeCodedEdition) of it. Thank you!

> [!WARNING]
> Every feature is in place, but some have not been tried for real yet: [docs/migration.md](docs/migration.md#not-tried-for-real-yet).

Moving from StremHU Source (upstream or fork): [magyarul](https://levfero.github.io/HunSource-plugin/switching/) | [in English](https://levfero.github.io/HunSource-plugin/en/switching/) | [docs/switching.md](docs/switching.md). The source of the guide website is in the
[site](site/src/content/docs) folder.

## Getting started

```sh
docker compose up -d --build
```

Then open the server in a browser at its address on your network, for example `http://192.168.1.10:7070`. Players get the
same address that you use here, so `localhost` is only good for players on the same machine.

1. Create the administrator. Do this right after the first start: until then, anybody who opens the page can do it.
2. Add your tracker accounts under *Trackerek*.
3. Copy the address of the add-on from *Lejátszó* into Nuvio or Stremio. It contains your key, so treat it like a password.

Other people get their own address, stream list and history under *Felhasználók*. An age limit can be set there for children: they
only get what is known to be meant for their age. This needs a free TMDb key, which can be entered under *Szerver*.

What comes first in the stream list and what a result looks like can be set under *Streamlista*. Templates saved from
AIOStreams can be loaded there too.

**HTTPS.** Some players only accept the add-on this way. It can be turned on under *Szerver*, with a free certificate for local
addresses, with a free name from DuckDNS or myaddr, or with your own certificate, and uses port 7443. Behind a reverse proxy
that takes care of HTTPS, set `HUNSOURCE_PUBLIC_URL` to the address that the outside world sees.

**VPN.** Under *VPN* you can add the WireGuard file of your provider. Only the torrent traffic goes through it, and while it is
on, the torrents never use the direct connection: if the tunnel breaks, they wait. Peers cannot connect to you through it,
so uploading may be slower. No extra rights or other containers are needed. *VPN ellenőrzése* shows which address the others see.

If you lose the password: `docker compose exec hunsource python -m hunsource reset-password NAME`

Everything else is set in the browser. These are only needed before the start:

| Setting | Default | |
| :--- | :--- | :--- |
| `HUNSOURCE_PUBLIC_URL` | none | only behind a reverse proxy: the outside address of the server |
| `HUNSOURCE_PORT` | `7070` | |
| `HUNSOURCE_HTTPS_PORT` | `7443` | only used if HTTPS is turned on |
| `HUNSOURCE_DATA_DIR` | `data` (`/data` in Docker) | database, signing key, downloads |
| `HUNSOURCE_TORRENT_LISTEN` | `0.0.0.0:6881,[::]:6881` | where to accept peers |
| `TZ` | that of the computer (`Europe/Budapest` in Docker) | the clock of the daily cleanup |

Whatever you have watched keeps seeding after a restart. How long it stays is set under *Szerver*: only as long as the
tracker requires (the default), for some days after it was last watched, or until you delete it. What still has to be
seeded according to the tracker is never deleted on its own, and if a tracker does not tell, nothing from that tracker
is. Deleting happens once a day, at 4 in the morning unless you choose another hour. Single torrents can be kept under
*Torrentek*, where you also see what is left of each.

The data folder also contains your tracker passwords and VPN keys: do not share it, and protect its backups as well.

**Backup.** The server saves its database every day, and before every update that changes it, to `backups` in the data folder.
Those of the last seven days are kept, and can be downloaded under *Szerver*. To put one back:

```bash
docker compose stop
docker compose run --rm hunsource python -m hunsource restore hunsource-2026-12-19-040000.zip
docker compose up -d
```

A backup from another computer has to be copied to the `backups` folder first. The downloaded torrents are not in it.

## Development

You need Python, [uv](https://docs.astral.sh/uv/) and [Node.js](https://nodejs.org/) 24.

```sh
cd web && npm ci && cd ..
python scripts/check.py
```

Read on: [guide](AGENTS.md), [architecture](docs/architecture.md), [decisions](docs/decisions.md).

## License

[GPL-3.0](LICENSE), like the original StremHU Source.
