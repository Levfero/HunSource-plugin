# What is done, and what is missing?

Compared with the [StremHU Source fork](https://github.com/Levfero/stremhu-source-VibeCodedEdition) (`30f55760`).

> [!WARNING]
> Not ready for everyday use: nobody has tried it with a real tracker and player yet.

## Done

- nCore: login, session renewal, search by IMDb identifier, downloading the `.torrent` file
- movies and series episodes (also from season packs), quality and language from the name, merging duplicates, ranking
- Stremio add-on: manifest and stream list
- playback while downloading: Range, HEAD, pausing, seeking, parallel viewers
- seeding continues after a restart or a crash
- cleanup based on nCore's hit and run list, the last time watched, and the storage limit
- users with API keys, from the command line

## Missing, in suggested order

| # | Feature | Area | Notes |
| ---: | :--- | :--- | :--- |
| 1 | HTTPS | `startup` | Stremio requires it for remote addresses; until then, use a reverse proxy |
| 2 | Torrent traffic through a VPN, stopping if the connection is lost | `engine` | until then, peers see your address |
| 3 | Other trackers: Bithumen, FileList, HunTorrent, InsanE, IPTorrents, Majomparádé | `discovery/trackers` | one file each |
| 4 | Subtitles from the torrent, ASS → WebVTT | new area | |
| 5 | Other identifiers (TMDb, TVDB, Kitsu, MAL), search by name, absolute episode numbers | `discovery` | needed for anime |
| 6 | Actual audio and subtitle tracks from the tracker's details page | `discovery` | for now only the name and the category decide |
| 7 | Web interface: users, trackers, torrents, log | `adapters` + React | |
| 8 | Settings for each user (language, resolution, order, exclusions) | `accounts` + `discovery/_steps.py` | |
| 9 | History; downloaded and last used torrents ranked first | `playback` | |
| 10 | Preloading the next episode | `playback` + `engine` | |
| 11 | Catalogue search, Kodi, Torznab, pairing | `adapters` | |
| 12 | Importing data from the old database | command line | |

## Not tried yet

- a real nCore account: login, search, and recognising the hit and run list
- how nCore counts seeding a partly downloaded torrent that was continued after a restart
- a real player (Stremio, Nuvio)
