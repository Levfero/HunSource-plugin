---
title: What can HunSource do?
description: The features of HunSource in detail, from searching to seeding.
---

:::tip[Try it without installing]
Click through the full admin interface with sample data in the [interactive demo](/HunSource-plugin/demo/?lang=en) (nothing is saved).
:::

## Plays while downloading

- **Starts in a few seconds.** No need to wait for the download: what you are watching always arrives first.
- **You can seek and pause.** If you jump ahead, the download continues from there.
- **Only downloads what you watch.** From a season pack, only the episode you have chosen. If you need all of it, you can ask for that too, by tracker or by torrent.
- **Prepares for the next episode.** When an episode has been downloaded, the beginning and the subtitles of the next one follow, from the same pack.
- **Converts nothing.** You get the original file, without any loss. That is why it runs on a Raspberry Pi too.
- **Several people can watch** at once, even the same movie.

In detail, with examples: [Playback and preloading](../playback/).

## Searches the trackers

- **Seven trackers:** nCore, HunTorrent, Majomparádé, BitHUmen, iNSANE, FileList and IPTorrents, with your own account.
- **Searches all of them at once.** If the same torrent is on several, it becomes one result, with the seeders added up. If one of the trackers is slow or down, you still get the results of the others.
- **Movies, series, anime, sports.** It understands the identifiers of IMDb, TMDb, TVDB, Kitsu and MyAnimeList. It finds an episode even when it is numbered from the beginning of the series (anime), uses four-digit year seasons (even if the catalogue calls 2026 season 77), or is named by air date (`2026.12.06`) or round (`R23`, e.g. Formula 1).
- **Searches by name too,** if the identifier finds nothing, or when you type into the search of your player.
- **Recognises the quality:** resolution, source, HDR and Dolby Vision, codec, sound format and language. On nCore it reads the languages of the sound and the subtitles from the page of the torrent.

## A stream list the way you like it

- **Your own order:** by number of seeders, language, resolution, source, HDR, sound format or tracker.
- **Hide what you do not need:** CAM, 3D, HDR, AV1 or x265, files that are too large, few seeders.
- **Only the best of each resolution,** if the list is too long.
- **What you already have comes first,** and partially downloaded files show their progress percentage. Then what you watched last, so you go on with a series from the same pack.
- **A separate “HunSource – Downloaded” row** in the player with the movies and series already downloaded or started on the server.
- **Your own look:** four ready-made cards (**Standard**, **Short**, **Classic**, **Cinema**), or a template of your own with a live preview. It knows the templates of AIOStreams too.

Everybody sets these for themselves on the [Stream list](../usage/#the-stream-list) page. In detail, with examples: [Search, stream list and templates](../stream-list/).

## Hungarian subtitles

- **The Hungarian subtitles of the torrent appear in the player,** matched to the right episode.
- **Subtitles in an old encoding are repaired,** so accented letters are right.
- **Styled (ASS) subtitles** are offered as they are and simplified too, for players that do not know them.
- **It can borrow from another torrent,** if the watched one has no Hungarian subtitles. This is off by default, because it may be out of sync.

In detail: [Hungarian subtitles](../subtitles/).

## Seeding and storage

- **Keeps seeding by itself,** after a restart too.
- **Watches the hit and run list.** What you still have to seed according to the tracker is never deleted on its own. If the tracker does not answer, nothing from there is deleted.
- **Cleans up every day,** in the hour you choose. You can set how many days a movie stays, and how much space may be used.
- **The [Torrents](../usage/#torrents) page is easy to follow:** how much is there, how much you have uploaded, how long it has to be seeded, and when it will be deleted. It can be searched and sorted even with hundreds of torrents.
- **Speed limits** for downloading and uploading, so that the others can use the network too.

In detail, with examples: [Seeding, storage and cleanup](../storage-seeding/).

## TorBox

- **If you subscribe to TorBox,** torrents that they already have start from there, without using the storage of your server.
- **New ones are uploaded to them too,** so that next time they can start from there. This can be turned off for each tracker.

In detail, together with the risks: [TorBox](../torbox/).

## Family

- **A user for everybody,** with an address, a stream list and a history of their own.
- **[Age limit](../family/) for children:** 6, 12, 16 or 18 years, by the Hungarian rating. What has no known rating is refused.
- **You see who is watching what** (live and in a searchable, filterable six-month watch history), can limit how many playbacks may run at once, and can set per-user **storage limits** and **allowed trackers**.

In detail, with examples: [Users, age limit and limits](../family/).

## Security

- **[HTTPS](../https-vpn/) with one click** on the home network, or with a free name of your own and a certificate that renews itself.
- **WireGuard VPN for the torrents.** If it breaks, the torrents stop, and do not go on with your own IP address. You can add several servers as a reserve, and check with a button if it works.
- **Everything stays with you.** Your passwords are on your own server, and the program sends no statistics.
- **A [backup](../usage/#backup) every day,** and before every update that changes the database.

## Convenience

- **Everything is set in the browser,** from a computer or a phone, in Hungarian or English. Settings take effect without a restart.
- **A detailed log,** with search and download, without passwords and keys.
- **The puli helps:** click on a question mark, and it explains the settings.

## What does it work with?

| Program | How |
| :--- | :--- |
| [Nuvio](../nuvio/) and [Stremio](../stremio/) | as an add-on |
| [Kodi](../kodi/) | with the Kodi add-on of StremHU, with a pairing code |
| [Prowlarr, Sonarr, Radarr](../torznab/) | as a Torznab indexer |
| StremHU Source | your [settings, accounts and downloads can be moved over](../switching/) (from upstream or a fork) |

## What it cannot do

- **It gives no catalogue, posters or descriptions.** For those you need [AIOMetadata](../catalogue/) or a similar add-on.
- **It does not convert video.** If your TV does not know the format, you have to choose another version.
- **It gives no tracker account.** It only works with what you already have.

Ready to [install it](../install/)?
