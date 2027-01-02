---
title: Troubleshooting
description: The most common problems, and what to do.
---

First look at the **Log** page, and turn on **Only errors and warnings**. If the web page does not open either, on the server:

```sh
docker compose ps
docker compose logs --tail 200
```

## The page does not open

- **Not from another device, but on the server it does:** do not use `localhost`, but the network address of the server. `hostname -I` tells it on Linux, `ipconfig` on Windows.
- **Nowhere:** is it running, according to `docker compose ps`? If it keeps restarting, the reason is at the end of the log.
- **It worked yesterday:** the server may have got a new address. Fix its address in your router.

### The port is taken

If Docker says `port is already allocated`, change the number on the **left side** in `compose.yaml`, for example `"7071:7070"`, and open it on port 7071.

For 6881 both sides have to be changed, and the same number has to be set under **Server → Torrent traffic → Connecting to the other downloaders**.

### “The server may not write into the folder of the downloads”

There are results, but nothing starts to play, and the log says `Permission denied`. You have set a folder of your own, and either its path is wrong, or the program has no right to it.

1. **First see if it is on the right disk.** The size has to be that of your large disk:

   ```sh
   docker compose exec hunsource df -h /data/downloads
   ```

   If you see the size of the system disk, there is a mistake in `compose.yaml`. It is usually in one of two places:

   - **on the right side of the colon:** it has to be exactly `/data/downloads`, not `/downloads`
   - **on the left side:** if the folder does not exist, Docker makes an empty one on the system disk without a word

   ```yaml
       volumes:
         - /home/hunsource:/data
         - /srv/large-disk/hunsource:/data/downloads
   ```

   Correct it, then run `docker compose up -d`. On OpenMediaVault the paths of the disks start with `/srv/dev-disk-by-uuid-`.

2. **Give the folder to the program**, which runs as user 1000:

   ```sh
   sudo chown -R 1000:1000 /your/folder
   docker compose restart
   ```

## The player does not accept the add-on

- The address starts with `localhost` or `127.0.0.1`: open the web page at its network address, and copy it from there.
- It only accepts `https` addresses: turn on [HTTPS](../https-vpn/).
- On web.nuvio.tv: you have to [allow the local network](../nuvio/#nuvio-in-the-browser) in your browser.
- The HTTPS address for the home network does not open either: some routers block names that lead to a local address (DNS rebind protection). Make an exception for `local-ip.medicmobile.org`, or use another DNS server, such as `1.1.1.1`.

## The home screen of the player is empty

This is not an error: HunSource has no catalogue. [Add one next to it.](../catalogue/)

## No results for a movie

If there is a reason, a line marked with ⚠️ tells it in place of the list. The most common ones:

| What it says | What to do |
| :--- | :--- |
| Your preferences hide all … results | loosen the filters on the **Stream list** page |
| No tracker is set up | add your account on the **Trackers** page |
| … is not available right now | the site of the tracker is down, try it later |
| This is above your age limit | because of the [age limit](../family/); an administrator can change it |
| The VPN is not connected now | look at the **VPN** page |

If it says nothing, your trackers do not have it. Try typing the title into the search of the player: it searches the trackers by name too.

If you are sure that they have it, the **Log** shows where the search got stuck: [Why was nothing found?](../how-it-works/#why-was-nothing-found)

## The tracker refuses the login

- Try the same name and password on the site of the tracker.
- With two-factor login you have to enter the **secret key**, not the six-digit code.
- If they are good there but not here, also give [the cookie of your browser as a fallback](../setup/#1-tracker-accounts).
- **Copy the cookie** from the browser in which you are using the page of HunSource. If you log out of the site of the tracker, you may need a new cookie.

## It stutters or starts slowly

1. **Few seeders.** Choose one that has more.
2. **The file is too large.** A 4K Remux can need 60–100 Mbit/s. Try 1080p.
3. **The Wi-Fi is slow.** Connect the server with a cable, and the TV too if you can.
4. **The disk is slow.** Use an SSD or a hard disk instead of an SD card.
5. **Port 6881 is closed.** If you open it on your router, more downloaders can reach you.

## Sound without a picture, or the other way round

Your player does not know the format, because HunSource converts nothing. Under **Stream list → Hide these**, hide the **AV1**, **x265** or **HDR** versions. If the sound is missing, choose another result, or try another player.

## The disk is full

Set a limit or a shorter time under **Server → Storage**, or delete some by hand on the **Torrents** page. What you still have to seed is never deleted on its own, so if there is little space, you may need a larger disk.

## Forgotten password

```sh
docker compose exec hunsource python -m hunsource reset-password NAME
```

## Something broke after an update

Put back the [backup](../usage/#backup) from before the update, and in `compose.yaml` write an earlier version instead of `latest`.
