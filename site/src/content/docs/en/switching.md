---
title: Moving from StremHU Source
description: How to switch from the original StremHU Source or a fork to HunSource without losing data or copying movies.
---

If you have been running the original **StremHU Source** (`s4pp1/stremhu-source`) or a fork of it (such as an anime or multi-manifest fork), HunSource includes a built-in `import-stremhu` command that migrates your setup without downloading or copying your files again.

## What comes along, and what does not

| Migrates automatically | Must be re-entered after first start |
| :--- | :--- |
| Users and their API keys (add-on URLs) | Web passwords (create the admin **with your old username**) |
| Stream list preferences and exclusions | TMDb API key (*Server* page) |
| Tracker accounts (username, password, 2FA) | HunTorrent browser cookie (*Trackers* page) |
| `.torrent` files and downloaded torrents (zero-copy hardlinks) | VPN WireGuard `.conf` file (*VPN* page, if used) |
| Saved “Continue Watching” playback links *(if `SESSION_SECRET` is provided)* | — |

## Notes for forks and custom server setups

- **Separate SSD + HDD disks (NAS / CasaOS):** If your old server kept settings (`/app/data/system`, `/database`, `/torrents`) on an SSD and downloads (`/app/data/downloads`) on a large HDD, mount the HDD folder at `/data/downloads`. Because source and target stay on the same filesystem, hardlinks work with zero copying, and HunSource measures free disk space on the HDD.
- **Behind a reverse proxy (Caddy, Nginx, Cloudflare Tunnel):** Old variables like `REVERSE_PROXY_DOMAIN`, `HOST_IP`, `LAN_URL`, and `TAILSCALE_IP` are not needed — set a single `HUNSOURCE_PUBLIC_URL=https://your-domain.example` instead. The add-on logo is served at `/logo.png` (as well as `/icon.png`), so existing Cloudflare Tunnel / proxy path filters keep working unchanged.
- **Multi-manifest fork endpoints (`/stremio-lan`, `/stremio-tailscale`):** HunSource uses a single `/api/{api_key}/stremio/manifest.json` endpoint (which works on LAN, Tailscale, and WAN with Split-DNS or `HUNSOURCE_PUBLIC_URL`). Any player still pointing at an old `-lan` or `-tailscale` path only needs to switch to `/stremio/`.
- **Anime forks:** Kitsu, MyAnimeList (MAL), absolute episode numbering, and styled ASS + WebVTT subtitles are built into HunSource out of the box.
- **`SESSION_SECRET` from an environment variable:** If the old server received `SESSION_SECRET` via an environment variable (no `system/session_secret` file exists), write its value into `system/session_secret` (`chmod 600`) before running `import-stremhu`, otherwise playback links already stored by players will stop working.

## Try it first without downtime

The two servers can run side by side on different ports (e.g. `7072`) with separate data folders, so you can test HunSource in one player first. **Do not let both servers seed the same torrent with the same tracker account at the same time.**

## Step-by-step migration

1. **Back up** the data folder of the old server (`/app/data`), at least its `system` folder (`system/database/app.db`).
2. **Stop the old server**, and make sure it does not restart automatically.
3. **Mount the folders** in `compose.yaml`:

   Single-disk setup:
   ```yaml
       volumes:
         - /path/to/the/old/data:/data
   ```

   Separate SSD + HDD setup (recommended if you already split them):
   ```yaml
       volumes:
         - /path/to/the/old/data:/data
         - /path/on/the/hdd/downloads:/data/downloads
   ```
   *(Tip: if you prefer a fresh SSD folder for HunSource such as `/home/user/hunsource/data:/data`, copy `system/database/app.db` and `system/session_secret` into it first and mount the same HDD downloads folder at `/data/downloads` — this leaves the original StremHU SSD folder completely untouched!)*

4. **If `SESSION_SECRET` was an environment variable**, save its value into `system/session_secret` (mode `0600`, without printing it to logs).
5. **Run the migration once as `root`** (because the old server ran as root):

   ```sh
   docker compose run --rm --user root hunsource python -m hunsource import-stremhu
   ```

   On servers without Docker Compose v2 (e.g. legacy `docker-compose` or CasaOS), you can run it directly with `docker run`:

   ```sh
   docker run --rm --network none --user root \
     -v /path/to/data:/data \
     -v /path/on/the/hdd/downloads:/data/downloads \
     ghcr.io/levfero/hunsource-plugin:latest \
     python -m hunsource import-stremhu
   ```

6. **Start HunSource** on the same port (`7070`) as the old server (with `HUNSOURCE_PUBLIC_URL` if behind a reverse proxy):

   ```sh
   docker compose up -d
   ```

7. **Create the admin right away:** open the web interface in your browser and create the administrator **with your old admin username** (this sets a new password). Then re-enter your TMDb API key (*Server*), HunTorrent browser cookie (*Trackers*), and WireGuard `.conf` (*VPN*, if used).

:::tip[Refreshing players (Nuvio / Stremio)]
Existing add-on URLs keep working immediately. Because Nuvio and Stremio cache the add-on's logo, name, and catalog list on installation, refresh/reload the add-on (or re-add it with the same URL) to see the new HunSource logo and the **HunSource – Downloaded** catalog row.
:::

## Going back

Nothing of the old server's database was modified, and the downloaded files exist under both names via hardlinks while taking up space only once. To roll back:
1. Stop HunSource.
2. Start the old StremHU Source container with its original folder.

:::caution[Seeding obligations (Hit & Run)]
The two servers maintain separate databases. Any new torrent downloaded in HunSource will not be seen or seeded by StremHU Source if you switch back — use rollback for real emergencies, not back-and-forth daily switching.
:::

## When you are sure (after 1–2 weeks)

While the old server's file entries remain in the downloads folder, deleting those old torrents in HunSource will not reclaim disk space (the old hardlink still holds the data). Once you are certain you will not go back:

```sh
docker compose stop
docker compose run --rm -it hunsource python -m hunsource forget-stremhu
docker compose up -d
```

Remember to add your new HunSource data (`hunsource.db`, `signing.key`, `torrents/`) to your server backups, and remove any required checks for the deleted old `system/database/app.db`.
