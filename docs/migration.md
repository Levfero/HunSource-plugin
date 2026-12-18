# Migration plan

How the features of the [StremHU Source fork](https://github.com/Levfero/stremhu-source-VibeCodedEdition) (`30f55760`) move
into this project. This is the single list of what is done, what comes next, and what is left behind on purpose.

> [!WARNING]
> Not ready for everyday use. The old server stays in use until milestone 8.

## How we migrate

1. **Knowledge moves, code does not.** The old code and its bug fixes tell us how trackers, players and libtorrent really
   behave. That becomes a test here first, and then the simplest code that passes it.
2. **Everything has one home.** A feature goes into the area it belongs to. If it needs changes in several areas, the plan
   is wrong, not the rule.
3. **One file per tracker.** Login, search, categories and the hit and run list of a tracker are all in its own file. Only
   what every tracker shares is in `base.py`.
4. **One milestone is one pull request.** The program works after each of them, and this page is updated in the same one.
5. **No switches for old behaviour.** Where the old project kept several variants, only the one that measured best moves.
6. **Nothing is called finished without being tried.** Tests never call a live site, so every milestone lists what still
   has to be tried for real. That needs the owner's account and permission.

## Done

- trackers (milestone 1): BitHUmen, FileList, HunTorrent, iNSANE, IPTorrents, Majomparádé and nCore, with two-factor login for
  nCore; the whole torrent is downloaded where the rules require it; a tracker that keeps failing is skipped for a while
- movies and series episodes (also from season packs), quality and language from the name, merging duplicates, ranking
- finding anime and everything else (milestone 2): `kitsu:`, `mal:`, `tmdb:` and `tvdb:` identifiers; episodes numbered by
  season or from the beginning of the series; series with two IMDb entries; search by name when the IMDb identifier finds
  nothing; openings, menus and other extras are never picked as an episode
- subtitles (milestone 3): Hungarian subtitle files of the watched torrent, matched to the episode; older encodings are
  turned into UTF-8; ASS is offered as it is and converted to WebVTT while it is read, so large files work too; borrowing
  from another torrent can be turned on
- a better stream list (milestone 4): the actual audio and subtitle languages from nCore's details page; downloaded torrents
  first, then the one this user watched last; stored search results are shown at once and refreshed in the background
- smoother playback (milestone 5): the end of a video is loaded as soon as it starts, because players read the index there;
  when an episode has been downloaded, the beginning, the end and the subtitles of the next one follow, from the same
  torrent only
- Stremio add-on: manifest, streams and subtitles
- playback while downloading: Range, HEAD, pausing, seeking, parallel viewers
- seeding continues after a restart or a crash; cleanup based on the trackers' hit and run lists, the last time watched, and
  the storage limit
- users with API keys, from the command line

## Milestones

The order follows what is needed to replace the old server: first find everything, then play it well, then manage it.

### 6. Users and web interface

Login, users, tracker accounts, torrents, log, and settings for each user (language, resolution, order, exclusions, borrowing subtitles). A new
React interface on top of a small API. Settings move from environment variables to the interface where that helps.

### 7. Network

HTTPS with a certificate for the local network, with your own certificate, or behind a reverse proxy. Torrent traffic through
WireGuard, stopping when the connection is lost, with several servers to fall back on.

### 8. Switching over

Importing users, tracker accounts, torrents and the signing key from the old database, so that seeding and the players' old
links continue. A trial period next to the old server, a published Docker image, and a guide for going back.

### Later, if needed

Automatic certificates with dynamic DNS, Torznab, Kodi with pairing, and search by name from the player.

## Left behind on purpose

| Old feature | Why |
| :--- | :--- |
| Switches for earlier behaviour (`*_POLICY=legacy` and similar) | only the best measured variant moves |
| Redis cache for subtitles | one process with a size-limited memory cache is enough |
| Roles and freely definable attribute tables | an administrator flag and a fixed list of qualities do the same |
| Storing tracker cookies | one login per start is cheap, and nothing sensitive has to be kept |
| Reading TMDb's web page in disguise | it is protected against programs; a free API key gives the same answer |
| "The Final Season is always season 4" | only true for one series; the catalogue tells the number of seasons |
| Looking for a series' second IMDb entry by its title | the search by name finds the same torrents |
| VPN speed test, event loop monitor | tools for development, not for everyday use |

## Tried for real

With nCore and Nuvio on Windows, 2026-12-18: login, search, playing a movie and an episode from a large pack (only that
episode was downloaded), the subtitle menu, the languages from the details page, and the hit and run list. nCore asks for
about 48 hours of seeding, and counts the time of partly downloaded torrents too.

## Not tried for real yet

- the other six trackers; their pages are only known from the old project's code
- two-factor login
- how much sooner a video and the next episode start since milestone 5
- deleting torrents that no longer have to be seeded
- Stremio, and Nuvio on phones and TVs
