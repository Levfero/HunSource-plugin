# Switching over from StremHU Source

> Also available on the user guide website:
> [Magyarul](https://levfero.github.io/HunSource-plugin/switching/) | [In English](https://levfero.github.io/HunSource-plugin/en/switching/)

Users, their add-on addresses and preferences, the tracker accounts, the `.torrent` files, the downloaded torrents and the
playback links that players have stored all come along — from both the original `s4pp1/stremhu-source` and forks (such as
anime or multi-manifest forks). The downloaded files do not have to be downloaded, copied or moved again.

Passwords, VPN files, the TMDb key and HunTorrent's browser cookie do not come along: they are stored differently, so they
have to be entered again.

## Notes for forks and reverse proxies

- **Reverse proxy (Caddy, Nginx, Cloudflare Tunnel):** Set `HUNSOURCE_PUBLIC_URL=https://your-domain.example`. Legacy
  variables (`REVERSE_PROXY_DOMAIN`, `HOST_IP`, `LAN_URL`, `TAILSCALE_IP`) are not needed. The logo is served at `/logo.png`
  (with `/icon.png` kept as an alias), so existing path filters keep working unchanged.
- **Multi-manifest forks (`/stremio-lan`, `/stremio-tailscale`):** HunSource uses a single `/api/{api_key}/stremio/manifest.json`
  endpoint. Players still configured with `-lan` or `-tailscale` paths only need to switch to `/stremio/`.
- **Anime forks:** Kitsu, MyAnimeList (MAL), absolute episode numbering, and styled ASS + WebVTT subtitles are built in.

## Try it first

The two servers can run next to each other with separate data. Start this one with other ports and an empty data folder, and
add it to one player. Do not let both seed the same torrent with the same tracker account at the same time.

## Move in

1. **Back up** the data folder of the old server (the one mounted to `/app/data`), at least the `system` folder in it.
2. **Stop the old server**, and make sure that it does not start again by itself.
3. Mount the same folder to `/data` in `compose.yaml`, instead of the named volume:

   ```yaml
       volumes:
         - /path/to/the/old/data:/data
   ```

   If the old server had its downloads on another disk (e.g. SSD for settings + HDD for downloads), mount that folder inside
   this one. The files get a second name via hardlinks on the same disk, with zero copying, and free disk space is measured
   on the downloads disk:

   ```yaml
       volumes:
         - /path/to/the/old/data:/data
         - /path/on/the/other/disk:/data/downloads
   ```

   *(Tip: if you want a separate SSD folder for HunSource such as `/home/user/hunsource/data:/data`, copy
   `system/database/app.db` into it before step 5 so the old SSD folder stays completely untouched.)*

   If the old server got its `SESSION_SECRET` from an environment variable, write its value into the file
   `system/session_secret` (`chmod 600`) in the data folder. Without it, links that players have stored stop working.

4. Take the data over. It has to run as root once, because the old server did:

   ```sh
   docker compose run --rm --user root hunsource python -m hunsource import-stremhu
   ```

   Without Docker Compose v2 (e.g. legacy `docker-compose` or CasaOS), run it directly with `docker run`:

   ```sh
   docker run --rm --network none --user root \
     -v /path/to/data:/data \
     -v /path/on/the/other/disk:/data/downloads \
     ghcr.io/levfero/hunsource-plugin:latest \
     python -m hunsource import-stremhu
   ```

5. Start the server on the same port as the old one, so the addresses in the players stay valid:

   ```sh
   docker compose up -d
   ```

6. Open it in a browser, and create the administrator **with your old user name**. This gives it a new password. Then
   re-enter your TMDb key (*Szerver*), HunTorrent cookie (*Trackerek*), and VPN file (*VPN*, if used).

If the old server was reached at an address with `https`, turn HTTPS on under *Szerver* as well (or set
`HUNSOURCE_PUBLIC_URL` behind a reverse proxy). If that address changes, the add-on has to be added to the players again.
Refresh/reload the add-on in Nuvio or Stremio so the new logo and the **HunSource – Downloaded** catalog appear.

## Going back

Nothing of the old server has been changed: its database is only read, and the downloaded files have two names but take up
space once. Stop this server, and start the old one with the same folder. What was downloaded since then is not in its
database, so it will not seed that (avoid switching back and forth daily because of tracker Hit & Run rules).

## When you are sure

While the old server's files are there, deleting a torrent here does not free up any space. When you no longer want to go back:

```sh
docker compose stop
docker compose run --rm -it hunsource python -m hunsource forget-stremhu
docker compose up -d
```

Remember to include `hunsource.db`, `signing.key` and `torrents/` in your server backups afterwards.
