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
| Only as long as it has to be seeded | the default; there is little space |
| For this many days after it was last watched | you can watch it again in the meantime |
| Until I delete it myself | there is space, and you want to collect |

## Torrents

The **Torrents** page shows what is on the disk, how long it has to be seeded, and when it will be deleted. The tabs sort them by what will become of them, and you can search and sort too. Click on a row for:

- **Keep it:** it is not deleted on its own.
- **Download everything** (on the **Files** tab): downloads the whole torrent, not only what you have watched. This way you can upload more.
- **Delete:** warns you if you should still seed it.

The colours and the bars are explained on the page [Seeding, storage and cleanup](../storage-seeding/).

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

If nothing is found for a movie or an episode, these lines show where it got stuck:

- **Kérés** (request): what the player asked for. For example, `imdb tt0988824 1x5` is episode 5 of season 1.
- **Trackerek** (trackers): how many torrents each tracker gave, and which one did not answer.
- **Értelmezés** (interpretation): the IMDb identifier and episode numbers that the server searched with. For series, the title is there too.
- **Találat** (result): how many playable files came out of it, and how long it took.
- **Nem értelmezhető azonosító** (unreadable identifier): the player sent an identifier that the server does not know.
- **Lejátszás** (playback): which file was started, and how long the first data took.

If you open the same thing again within a short time, only the **Kérés** line appears, because the server returns the finished list.

## Other programs

- **[Kodi](../kodi/):** with the Kodi add-on of StremHU, on the **Pair a device** page.
- **[Prowlarr, Sonarr, Radarr](../torznab/):** as a Torznab indexer, with the data on the **Player** page.
