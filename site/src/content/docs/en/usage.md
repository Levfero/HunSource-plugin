---
title: Everyday use
description: Order, looks, torrents, seeding, storage and backups.
---

## The stream list

The **Stream list** page is where you set what you see in the player.

![The Stream list page](../../../images/en/list.webp)

- **Order:** by default, what has the most seeders comes first. What is already downloaded, or what you watched last, always goes before it.
- **Only the best of each resolution:** if the list is too long, only the first few of each resolution stay.
- **Hide these:** what your TV cannot play (HDR, AV1, x265), or what you do not want (CAM, 3D).
- **Look of the results:** choose one of the cards, or make your own. Templates saved from AIOStreams can be loaded too. Partially downloaded video files show their download percentage.
- **Downloaded content:** movies and series already downloaded or started on the server appear in their own row (**HunSource – Downloaded**) in the player; you can turn it off here if you do not want it.
- **Show storage in the stream list:** the **💾 HunSource** card at the bottom of the results shows free storage (or your remaining storage limit) and the status of configured trackers (`🟢`/`🔴`). You can turn it off here.

## Seeding and deleting

What you have watched stays on the server and keeps seeding. Once a day the server looks at what can be deleted, and you can also run this check immediately with **Clean up now** (under **Server → Storage** and on the **Torrents** page). What you still have to seed according to the list of the tracker is **never deleted on its own**.

**Server → Storage** decides how long movies stay:

| Setting | When it is good |
| :--- | :--- |
| Only as long as it has to be seeded | there is little space |
| For this many days after it was last watched | the default; you can watch it again in the meantime |
| Until I delete it myself | there is space, and you want to collect |

## Torrents

The **Torrents** page shows what is on the disk, how long it has to be seeded, and when it will be deleted. You can search, filter and sort. Click on a row for:

- **Keep it:** it is not deleted on its own.
- **Download everything:** downloads the whole torrent, not only what you have watched. This way you can upload more.
- **Delete:** warns you if you should still seed it.

![The Torrents page](../../../images/en/torrents.webp)

## Backup

The server saves its settings every day, and keeps the last seven days. You can download them under **Server → Backup**. The movies are not in it, but your passwords are, so do not share it with anybody.

To put one back:

```sh
docker compose stop
docker compose run --rm hunsource python -m hunsource restore NAME-OF-THE-BACKUP.zip
docker compose up -d
```

## Log

The **Log** page shows everything that the server has done. If you ask somebody for help, download it here. There are no passwords or keys in it, but there are titles of movies. The log is only in Hungarian.

## Other programs

- **[Kodi](../kodi/):** with the Kodi add-on of StremHU, on the **Pair a device** page.
- **[Prowlarr, Sonarr, Radarr](../torznab/):** as a Torznab indexer, with the data on the **Player** page.
