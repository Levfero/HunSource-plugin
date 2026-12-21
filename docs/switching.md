# Switching over from StremHU Source

Users, their add-on addresses and preferences, the tracker accounts, the torrents and the links that players have stored all
come along. The downloaded files do not have to be downloaded, copied or moved again.

Passwords, VPN files and the TMDb key do not come along: they are stored differently, so they have to be entered again.

## Try it first

The two servers can run next to each other with separate data. Start this one with other ports and an empty data folder, and
add it to one player. Do not let both seed the same torrent with the same tracker account for long.

## Move in

1. **Back up** the data folder of the old server (the one mounted to `/app/data`), at least the `system` folder in it.
2. **Stop the old server**, and make sure that it does not start again by itself.
3. Mount the same folder to `/data` in `compose.yaml`, instead of the named volume:

   ```yaml
       volumes:
         - /path/to/the/old/data:/data
   ```

   If the old server had its downloads on another disk, mount that folder inside this one. The files get a second name there, so
   it has to be the same folder that the old server used:

   ```yaml
       volumes:
         - /path/to/the/old/data:/data
         - /path/on/the/other/disk:/data/downloads
   ```

   If the old server got its `SESSION_SECRET` from an environment variable, write its value into the file
   `system/session_secret` in the data folder. Without it, links that players have stored stop working.

4. Take the data over. It has to run as root once, because the old server did:

   ```sh
   docker compose run --rm --user root hunsource python -m hunsource import-stremhu
   ```

5. Start the server on the same port as the old one, so the addresses in the players stay valid:

   ```sh
   docker compose up -d
   ```

6. Open it in a browser, and create the administrator **with your old user name**. This gives it a new password.

If the old server was reached at an address with `https`, turn HTTPS on under *Szerver* as well. If that address changes, the
add-on has to be added to the players again.

## Going back

Nothing of the old server has been changed: its database is only read, and the downloaded files have two names but take up
space once. Stop this server, and start the old one with the same folder. What was downloaded since then is not in its
database, so it will not seed that.

## When you are sure

While the old server's files are there, deleting a torrent here does not free up any space. When you no longer want to go back:

```sh
docker compose stop
docker compose run --rm -it hunsource python -m hunsource forget-stremhu
docker compose up -d
```
