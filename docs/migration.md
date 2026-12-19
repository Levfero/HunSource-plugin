# Migration plan

How the features of the [StremHU Source fork](https://github.com/Levfero/stremhu-source-VibeCodedEdition) (`30f55760`) move
into this project. This is the single list of what is done, and what is left behind on purpose.

> [!NOTE]
> Everything has moved, but not everything has been tried for real; see the end of this page. [switching.md](switching.md)
> tells how to replace the old server, and how to go back.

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
- users and web interface (milestone 6): login, administrators, and an add-on address for each user; tracker accounts that
  can be changed while the server is running; torrents, with a warning before deleting one that still has to be seeded;
  storage limits, TMDb key and log; for each user the order of the stream list, what to hide, and borrowing subtitles
- network (milestone 7): HTTPS with a certificate for local addresses, with one's own, or behind a reverse proxy; torrent
  traffic through WireGuard, which stops when the connection is lost, with several servers to fall back on
- switching over (milestone 8): users with their add-on addresses and preferences, tracker accounts, torrents and the key of
  the playback links are taken over from the old database, without copying the downloads, and with a way back:
  [switching.md](switching.md); torrents can be marked to be kept for good; an image is published from every state of `main`
- search by name from the player: the torrents of the trackers as movies and series, with a list of episodes for packs
- the look of the results in the player, with templates in the language of AIOStreams, a preview and cards to choose from
- who watches what, a limit on parallel streams for each user, limits for the torrent traffic, the codec and the sound in the
  stream list, and showing only the best few results of each resolution
- Torznab, so that Prowlarr, Sonarr and Radarr can search the trackers and get the `.torrent` files
- what the old server could order by and hide: source, HDR, sound, tracker and 3D; its settings of the torrent connections;
  whole torrents one by one; ignoring the hit and run list of a tracker; a test for the VPN and a restart from the page
- a backup every day and before updates, which can be downloaded and put back
- the Kodi add-on of StremHU (`plugin.video.stremhu`), with pairing by a short code
- a free name from DuckDNS or myaddr that follows the address of the server, with a certificate that renews itself

All milestones are finished.

## Left behind on purpose

| Old feature | Why |
| :--- | :--- |
| Switches for earlier behaviour (`*_POLICY=legacy` and similar) | only the best measured variant moves |
| Redis cache for subtitles | one process with a size-limited memory cache is enough |
| Roles and freely definable attribute tables | an administrator flag and a fixed list of qualities do the same |
| Storing the cookies of every tracker | one login per start is cheap; only HunTorrent needs it, where a program cannot log in |
| Reading TMDb's web page in disguise | it is protected against programs; a free API key gives the same answer |
| "The Final Season is always season 4" | only true for one series; the catalogue tells the number of seasons |
| Looking for a series' second IMDb entry by its title | the search by name finds the same torrents |
| VPN speed test, event loop monitor, metrics, verbose log | tools for development, not for everyday use |
| Ordering by codec, sound channels and special editions | the codec can be hidden, the rest hardly ever decides |
| Switches for merging the same torrent and for marking what is downloaded | no reason to turn them off; a template can leave the mark out |
| A shortest seeding time for each tracker | the trackers' own lists decide; a torrent can be kept by hand |
| Cleaning up at once, with a button | it runs every day; single torrents can be deleted by hand |
| Changing the torrent settings with an add-on key | only administrators may change them |

## Tried for real

With nCore and Nuvio on Windows, 2026-12-18: login, search, playing a movie and an episode from a large pack (only that
episode was downloaded), switching to the next episode, the subtitle menu, the languages from the details page, and the hit
and run list. nCore asks for about 48 hours of seeding, and counts the time of partly downloaded torrents too.

With real WireGuard in an isolated network, 2026-12-18: downloading, losing the tunnel in the middle of it, and continuing.
The packets were captured, and nothing got past the tunnel, not even a name lookup.

With a server of Proton VPN, 2026-12-19: connecting, announcing to a public tracker, losing the connection and coming back.
Every packet that left the container went to the VPN server.

## Not tried for real yet

- the other six trackers; their pages are only known from the old project's code
- HunTorrent with the cookie of a browser; that it needs the name of the browser, and how to tell that somebody is logged in,
  comes from Jackett's description of the site
- two-factor login
- the newer pages of the web interface with real accounts; so far only with a pretended tracker
- moving in with a real data folder of the old server; so far only with one made for the tests
- downloading at full speed through a real VPN provider, and HTTPS with Stremio and Nuvio
- the remaining seeding time on the page of the torrents; nCore's list has been read for real, but not with a torrent of this
  server that still had to be seeded
- a free name with the real DuckDNS, myaddr and Let's Encrypt; the certificate part has only been tried with the official
  test server of the latter
- Kodi, Prowlarr, Sonarr and Radarr; their side is only known from their code and documentation
- searching from the player with real trackers
- deleting torrents that no longer have to be seeded
- Stremio, and Nuvio on phones and TVs
