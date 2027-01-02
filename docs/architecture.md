# Architecture

One process and one data folder, without external services. The goal is that a change should only touch the code in one
place.

```mermaid
flowchart TD
    main["__main__ · command line"] --> startup["startup · puts it together"]
    startup --> adapters
    subgraph adapters["adapters · outside world"]
        stremio["stremio"]
        media["media"]
        web["web · pages"]
    end
    adapters --> areas
    subgraph areas["areas"]
        subtitles["subtitles"] --> playback["playback"]
        preferences["preferences"] --> cards["cards"]
        cards --> playback
        playback --> retention["retention"]
        retention --> discovery["discovery"]
        discovery --> engine["engine"]
        discovery --> metadata["metadata"]
        vpn["vpn"] --> engine
        playback --> cloud["cloud"]
        cloud --> engine
        accounts["accounts"]
    end
    areas --> core["core · shared foundation"]
```

Every arrow points downwards. `import-linter` checks the order and protects the inner modules of the areas; its rules
are at the end of `server/pyproject.toml`.

| Layer | Its job | What it does not know |
| :--- | :--- | :--- |
| `adapters` | HTTP, the formats of the players, the API of the web interface | how to search or download |
| `areas/subtitles` | which subtitles to offer, and their text in a form players can show | how a file is downloaded |
| `areas/cards` | what a result looks like in the player, from the user's template | who wants it and where it is shown |
| `areas/playback` | signed links, requested ranges, what each user watched, loading in advance | HTTP, libtorrent |
| `areas/preferences` | what each user wants to see in the stream list, and in which order | where the results come from |
| `areas/discovery` | trackers, reading names, ranking, the subtitle files of a video, downloaded `.torrent` files | how a result reaches the player |
| `areas/retention` | what was watched, how long to keep it, what may be deleted | how downloading or deleting works |
| `areas/engine` | downloading, reading, seeding; the only place with libtorrent | where a torrent came from |
| `areas/vpn` | the tunnel for the torrent traffic, and the next server if one does not answer | torrents, trackers |
| `areas/cloud` | what TorBox has, reading it from there, and giving it what it lacks | who is watching, storage |
| `areas/metadata` | which movie or episode an identifier means, under every title and number | trackers, torrents |
| `areas/accounts` | users, passwords, logging in, API keys | everything else |
| `core` | settings, database, cache, errors, logging | any of the areas |

## The path of a request

**Stream list** – `GET /api/{key}/stremio/stream/{type}/{id}.json`

1. The `stremio` adapter reads the identifier and turns it into a `MediaId`.
2. `Metadata.identify` tells what it means: IMDb identifiers, titles, and the number of the episode.
3. `Discovery.find` searches every tracker at once, while `Metadata.add_numbers` looks up the other numbers of the episode.
   A failing or slow tracker only loses its own results; its error is shown at the end of the list.
4. For each result: download the `.torrent` file (once, then it comes from the database) → `pick_file` → `describe`.
5. If nothing was found, the same again by name, one title after the other until something fits. These torrents must also have
   the title in their name, and must not be listed under the IMDb identifier of something else. This takes at most 20 seconds;
   whatever was found until then is shown. `Discovery.releases` does the same for Prowlarr, Sonarr and Radarr.
6. `merge_duplicates` → a first order, with the actual languages from the trackers' details pages where they are known. The best
   results without them are looked up for at most 2 seconds; the rest arrives in the background.
7. So far the result is the same for everybody, so it can be shared. From here `adapters/results.py` goes on, for Stremio, Nuvio
   and Kodi alike: `Playback.in_cloud` asks which ones TorBox has, and `arrange` leaves out what this user does not want to
   see, and sorts the rest by their preferences. For a user with fewer trackers, `adapters/reach.py` has searched the others
   as well, and kept what TorBox has.
8. `Playback.choices` puts downloaded torrents first, then the one this user watched last. What does not fit in the user's
   storage limit is left out, with an explanation.
9. `Playback.token` gives every result a signed link.

**Search** – `GET /api/{key}/stremio/catalog/{type}/search/search={text}.json`

1. `Discovery.search` asks every tracker by name, and reads the `.torrent` files of the results. A torrent with episodes is a
   series, the others are movies.
2. Our own identifiers (`hunsource:{tracker}:{torrent}:{file}`) lead straight to a file: `Discovery.find_listed` gives a single
   source, and from there everything is the same as above. The user's preferences do not hide what was chosen by name.

**Playback** – `GET /api/{key}/stream/{token}`

1. `Playback.open` checks the token and the range. If TorBox has the video, it is read through `Cloud` and the next steps are
   skipped, unless it is whole on the server or was begun from the torrent. If `Cloud` breaks off, the rest of the range comes
   from the torrent.
2. `Retention.watched` notes that the torrent is being watched.
3. `Engine.read` adds the torrent and requests 32 MiB ahead of the playback position, with deadlines. This window moves
   along with playback; when the player leaves, the unused pieces are no longer wanted.
4. Viewers who need the same piece share a single read.
5. `Preloader` reads in the background what the player is going to need soon: the end of the video when it starts, and parts
   of the next episode when nothing is missing from this one.
6. Once the video is really being watched, `Cloud.offer` gives the torrent to TorBox too, if that is turned on for its tracker.

**Subtitles** – `GET /api/{key}/subtitles/{token}/{file name}`

1. The stream list already contains them. Players that ask separately get those of the torrent being watched:
   `Playback.now_playing` knows which one that is, even if the player does not say.
2. `Subtitles.open` reads the file through `Playback.open`, like a video. The extension asked for decides the format.

## The web interface

The `web` folder is a React application. `npm run build` turns it into static files, which `adapters/pages.py` serves next
to the API, so there is still a single process and a single address.

- The pages talk to `adapters/web` under `/web`. The browser is recognised by a cookie that JavaScript cannot read and that
  is only sent to `/web`; players use the key in their address under `/api`, and never the cookie.
- `web/openapi.json` describes this API. The server writes it (`scripts/update_api.py`), and the TypeScript types are
  generated from it. If the two sides do not match, the check fails.
- `src/app.tsx` lists the pages, `src/ui.tsx` contains the shared pieces, `src/filters.tsx` the filters of the lists, and
  `src/api.ts` the connection.

## The network

- Every answer uses the address that the question came to (`adapters/address.py`), so the links work on the local network,
  over HTTPS and by name alike. `HUNSOURCE_PUBLIC_URL` overrides this behind a proxy.
- `adapters/https.py` runs the same application on a second port. It looks for a newer certificate twice a day, and takes it
  over without interrupting anybody.
- A free name (`adapters/ddns.py`) can lead to the server, with a certificate from Let's Encrypt (`adapters/acme.py`). Both
  are kept up to date by the same background task as the other certificates.
- The engine starts with a `Network`: `Direct`, or a `Proxy` on this machine. With the VPN on, it only ever gets the latter:
  the entrance of the tunnel. `Vpn` runs `wireproxy`, which carries what comes in there over WireGuard.

```mermaid
flowchart LR
    engine["engine · libtorrent"] -->|SOCKS5| wireproxy -->|WireGuard| provider["VPN provider"] --> swarm["peers, trackers' announce"]
    rest["everything else"] --> network["players, catalogues, trackers' pages"]
```

## The life of a torrent

```mermaid
stateDiagram-v2
    [*] --> Watched: first read
    Watched --> Seeding: not read for 60 seconds
    Seeding --> Watched: a missing part is read
    Seeding --> Seeding: restart
    Seeding --> [*]: retention allows deleting it
```

The two states differ in their connections: while a torrent is watched, the engine also keeps the seeders; while it only
seeds, it keeps just the downloaders. Switching re-adds the torrent, keeping the existing pieces and the counters.

| Place in the data folder | Contents |
| :--- | :--- |
| `hunsource.db` | users, tracker accounts, downloaded `.torrent` files, languages of torrents, what was watched |
| `backups/` | a copy of the database, the signing key and the certificates for each of the last days |
| `torrents/<id>.resume` | the state of one torrent, used to continue after a restart |
| `downloads/<id>/` | the files of one torrent |

The state is saved at the first read, then every minute, and at shutdown. Cleanup runs once a day, at
the hour set under *Szerver*; if the server was not running then, it is made up for 10 minutes after the start.

## Tests

`tests/swarm.py` starts a real, local torrent network, and `tests/fake_ncore.py` stands in for the tracker. Together they
make it possible to check the whole path byte by byte, without internet access. `tests/tracker_sites.py` has the pages of the
other trackers, `tests/browser.py` is a visitor of the pages,
and `tests/builders.py` makes torrents for tests that only look at names.
