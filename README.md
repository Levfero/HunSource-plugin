<div align="center">

<img src="web/public/logo.svg" alt="HunSource" width="440">

**Watch what your own tracker accounts have, in Nuvio and Stremio, while it is still downloading.**

[![User guide in English](https://img.shields.io/badge/User_guide-English-0f766e?style=for-the-badge)](https://levfero.github.io/HunSource-plugin/en/)
[![User guide in Hungarian](https://img.shields.io/badge/%C3%9Atmutat%C3%B3-Magyar-2563eb?style=for-the-badge)](https://levfero.github.io/HunSource-plugin/)
[![Demo](https://img.shields.io/badge/Demo-Try_it_online-7c3aed?style=for-the-badge)](https://levfero.github.io/HunSource-plugin/demo/?lang=en)

[![Check](https://github.com/Levfero/HunSource-plugin/actions/workflows/check.yaml/badge.svg?branch=main)](https://github.com/Levfero/HunSource-plugin/actions/workflows/check.yaml)
[![Docker image: amd64, arm64](https://img.shields.io/badge/Docker-amd64_%7C_arm64-2496ed?logo=docker&logoColor=white)](https://github.com/Levfero/HunSource-plugin/pkgs/container/hunsource-plugin)
[![License: GPL-3.0](https://img.shields.io/badge/License-GPL--3.0-blue)](LICENSE)

🇭🇺 **Magyarul:** [telepítés](https://levfero.github.io/HunSource-plugin/install/) · [első lépések](https://levfero.github.io/HunSource-plugin/setup/) · [mit tud?](https://levfero.github.io/HunSource-plugin/features/) · [hibaelhárítás](https://levfero.github.io/HunSource-plugin/troubleshooting/) · [demó](https://levfero.github.io/HunSource-plugin/demo/?lang=hu)

</div>

HunSource is a self-hosted add-on for a small server that is always on, such as a Raspberry Pi or a NAS. You choose a movie
in the player, it finds the movie on your trackers, and the playback starts in a few seconds. Its pages are in Hungarian and
English. It is not affiliated with Nuvio or Stremio.

| The stream list, the way you like it | What is on the disk, and until when |
| :---: | :---: |
| [![The Stream list page](site/src/images/en/list.webp)](https://levfero.github.io/HunSource-plugin/en/stream-list/) | [![The Torrents page](site/src/images/en/torrents.webp)](https://levfero.github.io/HunSource-plugin/en/storage-seeding/) |

## What can it do?

| Feature | In short |
| :--- | :--- |
| ▶️ **[Plays while downloading](https://levfero.github.io/HunSource-plugin/en/playback/)** | You can seek and pause. From a season pack only the chosen episode is downloaded, and the next one is prepared. Nothing is converted. |
| 🔎 **[Searches seven trackers at once](https://levfero.github.io/HunSource-plugin/en/stream-list/)** | nCore, HunTorrent, Majomparádé, BitHUmen, iNSANE, FileList and IPTorrents, with your own accounts. The same torrent on several of them is one result. |
| 🎛️ **[Your own stream list](https://levfero.github.io/HunSource-plugin/en/stream-list/)** | Order and filters by language, resolution, source, HDR, sound or seeders. The look comes from a ready-made card or your own template, also from AIOStreams. |
| 💬 **[Hungarian subtitles](https://levfero.github.io/HunSource-plugin/en/subtitles/)** | Those in the torrent appear in the player, with the right accented letters. |
| 🌱 **[Looks after your ratio](https://levfero.github.io/HunSource-plugin/en/storage-seeding/)** | It keeps seeding, and never deletes on its own what the tracker still wants you to seed. The rest is cleaned up every day. |
| 👨‍👩‍👧 **[Made for a family](https://levfero.github.io/HunSource-plugin/en/family/)** | Everybody has an address, a stream list and a history of their own. There are age, storage and playback limits, and allowed trackers. |
| 🔒 **[HTTPS and VPN](https://levfero.github.io/HunSource-plugin/en/https-vpn/)** | HTTPS with one click. WireGuard for the torrents only: if it breaks, they stop, and never use your own address. |
| ☁️ **[TorBox](https://levfero.github.io/HunSource-plugin/en/torbox/)** | With a subscription, what TorBox already has starts from there, without using your disk. |

**Works with** [Nuvio](https://levfero.github.io/HunSource-plugin/en/nuvio/),
[Stremio](https://levfero.github.io/HunSource-plugin/en/stremio/),
[Kodi](https://levfero.github.io/HunSource-plugin/en/kodi/), and
[Prowlarr, Sonarr and Radarr](https://levfero.github.io/HunSource-plugin/en/torznab/).

It gives no tracker account, and no posters or descriptions. For those, the guide has a
[ready-made catalogue](https://levfero.github.io/HunSource-plugin/en/catalogue/) and
[Hungarian collections for Nuvio](https://levfero.github.io/HunSource-plugin/en/nuvio/#hungarian-collections).

> [!NOTE]
> Every feature is in place, but some have not been tried for real yet: [the list of them](docs/migration.md#not-tried-for-real-yet).

## Getting started

You need [Docker](https://docs.docker.com/engine/install/). In more detail:
[Linux](https://levfero.github.io/HunSource-plugin/en/install/) ·
[Raspberry Pi and NAS](https://levfero.github.io/HunSource-plugin/en/raspberry-nas/) ·
[Windows](https://levfero.github.io/HunSource-plugin/en/windows/)

```sh
mkdir hunsource && cd hunsource
curl -fsSLO https://raw.githubusercontent.com/Levfero/HunSource-plugin/main/compose.yaml
docker compose up -d
```

1. **Open the server in a browser** at its address on your network, for example `http://192.168.1.10:7070`. Players get the
   same address that you use here, so `localhost` is only good for players on the same machine.
2. **Create the administrator** right away: until then, anybody who opens the page can do it.
3. **Add your accounts** on the **Trackers** page.
4. **Copy the address of the add-on** from the **Player** page into Nuvio or Stremio. It contains your key, so treat it like
   a password.

To update, run `docker compose pull`, then `docker compose up -d`. Your settings stay.

> [!WARNING]
> Do not open port 7070 to the internet. To watch away from home, use
> [Tailscale, a tunnel or a reverse proxy](https://levfero.github.io/HunSource-plugin/en/remote/).

**Coming from StremHU Source?** Your settings, accounts and downloads
[can be moved over](https://levfero.github.io/HunSource-plugin/en/switching/).

## Running it

### Settings before the start

Everything else is set in the browser.

| Variable | Default | What it is for |
| :--- | :--- | :--- |
| `HUNSOURCE_PUBLIC_URL` | none | the outside address of the server, only behind a reverse proxy |
| `HUNSOURCE_PORT` | `7070` | the pages and the players |
| `HUNSOURCE_HTTPS_PORT` | `7443` | the same, encrypted, if HTTPS is turned on |
| `HUNSOURCE_TORRENT_LISTEN` | `0.0.0.0:6881,[::]:6881` | where other downloaders reach you |
| `HUNSOURCE_DATA_DIR` | `data` (`/data` in Docker) | database, signing key, downloads |
| `TZ` | that of the computer (`Europe/Budapest` in Docker) | the clock of the daily cleanup |

The data folder also contains your tracker passwords and VPN keys: do not share it, and protect its backups as well.

### Putting back a backup

The server saves its database every day, and before every update that changes it, to `backups` in the data folder. Those of the
last seven days are kept, and can be downloaded on the **Server** page. The downloaded torrents are not in them.

```sh
docker compose stop
docker compose run --rm hunsource python -m hunsource restore hunsource-2026-12-19-040000.zip
docker compose up -d
```

A backup from another computer has to be copied to the `backups` folder first.

### Forgotten password

```sh
docker compose exec hunsource python -m hunsource reset-password NAME
```

Anything else: [troubleshooting](https://levfero.github.io/HunSource-plugin/en/troubleshooting/).

## Development

You need Python, [uv](https://docs.astral.sh/uv/) and [Node.js](https://nodejs.org/) 24.

```sh
npm ci --prefix web
npm ci --prefix site
python scripts/check.py
```

Read on: [guide for developers](AGENTS.md) · [architecture](docs/architecture.md) · [decisions](docs/decisions.md) ·
[source of the user guide](site/src/content/docs)

## Thanks

HunSource is a rewrite of [StremHU Source](https://github.com/s4pp1/stremhu-source) with a structure that is easier to extend.
The original program, and the knowledge of how the trackers work, is the work of [Sappi (s4pp1)](https://github.com/s4pp1) and
its contributors. In between there was a [fork](https://github.com/Levfero/stremhu-source-VibeCodedEdition) of it. Thank you!

Licensed under [GPL-3.0](LICENSE), like the original.
