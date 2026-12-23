# Guide for developers and AI agents

A self-hosted Stremio/Nuvio add-on that plays videos from the user's trackers while they are downloading. How it is
built: [docs/architecture.md](docs/architecture.md), why it is built that way: [docs/decisions.md](docs/decisions.md),
what is still missing: [docs/migration.md](docs/migration.md).

## Commands

```sh
python scripts/check.py                  # formatting, lint, types, module boundaries, unused code, security, tests;
                                         # CI runs the same, and only publishes the image of `main` if it passes
python scripts/check.py server           # only one part; the others are `web` and `site`
cd server
uv run ruff format .                     # fix formatting
uv run pytest tests/test_engine.py -k pause
uv run python -m hunsource serve           # http://127.0.0.1:7070
uv run python ../scripts/update_api.py     # after changing `adapters/web`: writes web/openapi.json
cd ../web
npm ci                                   # once, and after changing the packages
npm run dev                              # the pages with live reload, in front of the server above
npm run format
cd ../site                               # the user guide; it needs its own `npm ci`
npm run dev
```

A change is done when `python scripts/check.py` passes.

## Where does it go?

| Task | Place |
| :--- | :--- |
| New tracker | one new file: `server/hunsource/areas/discovery/trackers/<name>.py`, modelled on `ncore.py` |
| Searching, filtering, ranking | a new step in `discovery/_steps.py`, called from `find` in `_service.py` |
| Tracker accounts: adding, saving, their settings | `discovery/_accounts.py` |
| Stored `.torrent` files, and languages from the details pages | `discovery/_library.py` |
| Season and episode numbers in names | `discovery/_numbering.py`, with a row for each case in `test_episode_picking.py` |
| Which file of a torrent to play | `discovery/_picking.py`, with the real torrent as a case in `test_episode_picking.py` |
| What a player gets for a video, in which order, and why not everything | `adapters/results.py`, for every player; `areas/preferences/_arrange.py` |
| The storage card at the end of the stream list | `adapters/storage_card.py` |
| The storage limit of a user | `areas/retention/_quota.py` |
| Which subtitle files belong to a video | `discovery/_subtitles.py` |
| Labels and formats of subtitles | `areas/subtitles` |
| Languages from a tracker's details page | `details` in the tracker's file, and `discovery/_tracks.py` |
| Quality and language from names | `discovery/_names.py` |
| New catalogue of movies or series | one new file in `areas/metadata/catalogs`, used in `areas/metadata/_service.py` |
| Downloading, seeding, peers, pieces | `areas/engine` |
| VPN | `areas/vpn`; what libtorrent may use is in `areas/engine/_settings.py` |
| HTTPS, addresses of the server | `adapters/https.py`, `adapters/address.py` |
| Free name with its certificate | `adapters/ddns.py`, `adapters/acme.py` |
| Moving in from StremHU Source | `adapters/stremhu.py` |
| What may be deleted, and when | `areas/retention/_rules.py` |
| What the page of the torrents shows | `Engine.details`, `Retention.torrents`, `web/src/pages/torrents.tsx` |
| Search by name from the player | `adapters/catalog.py`, `Discovery.search`, `list_episodes` in `discovery/_picking.py` |
| What a result looks like in the player | `areas/cards`: data in `_fields.py`, our own cards in `_presets.py`, and `web/src/pages/cards.tsx` |
| Kodi | `adapters/kodi.py`, `accounts/_pairing.py` |
| Prowlarr, Sonarr, Radarr | `adapters/torznab.py`, `Discovery.releases` |
| Age ratings and limits | `metadata/_ages.py`, `Metadata.check_age`, `max_age` of the user |
| Who is watching what | `playback/_history.py` |
| New player or API | a new adapter in `server/hunsource/adapters`, connected in `startup.py` |
| New page | `web/src/pages/<name>.tsx`, and a line in `GROUPS` in `web/src/app.tsx`, with an icon from `icons.tsx` |
| A field, a form or a question on a page | `web/src/ui.tsx`; searching in a list: `web/src/filters.tsx` |
| Longer explanation of a setting | a `Help` (`web/src/puli.tsx`) as the `aside` of its `Card` |
| API of the pages | `adapters/web`; a new address also has to be listed in `test_web.py`, with who may use it, and new `GET` endpoints or response fields added to `web/src/demo.ts` |
| Interactive demo of the admin UI | `web/src/demo.ts` (built from `web/` into `site/dist/demo` during `site` build) |
| What a user can set about the stream list | `areas/preferences`, and `web/src/pages/preferences.tsx` |
| New setting of the server | the model of the area it belongs to, stored with `core/settings.py`; `core/config.py` only if it is needed before the start |
| A text that the user sees | an error or a `Text` on the server, `t("...")` on the pages; a test tells if it has no translation |
| What users read: installation, features, integrations, settings, troubleshooting | `site/src/content/docs`, in Hungarian, and the same in `en`, with screenshots in `site/src/images/{hu,en}` |
| Another language | `core/texts.py` and a file like `core/english.py`; `web/src/language.ts` and a file like `web/src/english.ts` |
| What is checked, and how strictly | `scripts/check.py`, `[tool.ruff.lint]` in `server/pyproject.toml`, `web/biome.json` |
| The log: what is kept, and what is cut from it | `core/log.py`, `web/src/pages/log.tsx` |
| Backups, and what they contain | `core/backup.py` |
| Change to an existing table | a new step at the end of `core/migrations.py` |

## Rules

- Areas (`areas/*`) use each other only through the names exported in `__init__.py`. A module starting with an
  underscore belongs to its own package. `import-linter` checks this; move the code to its place instead of relaxing
  the rule.
- No module-level state. Every object is created in `startup.py` and passed to its users as a parameter.
- Areas know nothing about HTTP: they raise the errors in `core/errors.py`, and `adapters/errors.py` picks the status
  code.
- Every wait on the network has a time limit, and every cache has a size limit: use `Cache` or `Latest` from `core/cache.py`.
- Background work goes through `core/tasks.py`, so that it always has an owner that ends it.
- Before writing a helper, look at the table under *What several places need is written once* in `docs/decisions.md`.
- Passwords, cookies, keys, tokens and download addresses must never appear in logs, error messages or a `repr`.
- A bug fix starts with a failing test. Test playback with a real torrent (`tests/swarm.py`), not with a stand-in for
  libtorrent.
- Tests must not call a live tracker. What several test files need is in a module without `test_`, e.g. `tests/browser.py`.
- Documentation, comments, docstrings and commit messages are in English. The description of a pull request is in
  Hungarian.
- What the program shows is written in Hungarian in the code, and its English translation is in `core/english.py` or
  `web/src/english.ts`. Values go into a text as parameters (`{name}`), never with an f-string: it could not be
  translated. The log and the command line are only in Hungarian.
- If a check complains, change the code. An exception (`noqa`, `biome-ignore`) needs its reason next to it, unless the
  line itself makes it plain.
- Every new feature and every change that users notice must be documented on the guide website (`site/src/content/docs`),
  in both Hungarian and English, with exact page labels, usage examples, and updated screenshots (`site/src/images/{hu,en}`)
  where helpful (including `features.md` and the relevant section under *Funkciók / Features* or *Integrációk / Integrations*).
- When changing `adapters/web` response schemas or adding new `GET /web/*` endpoints, update the sample data in
  `web/src/demo.ts` so the interactive demo on the guide website stays working and up to date.
- Comments explain why, not what the code already says. Use plain, common words for new concepts.

## Traps

- **libtorrent holds the GIL while it destroys a session.** Pause it first and wait for the trackers to respond
  (`TorrentSession._say_goodbye`), otherwise the whole program freezes.
- **A torrent with no wanted piece introduces itself as upload-only**: seeders disconnect, and libtorrent does not try
  them again later. For watching, always add it together with the first *missing* piece (`Engine._add`), even if it was
  seeding until then (`Engine._readd`).
- **With the VPN on, nothing may use the direct connection.** If something goes wrong, the torrents have to stop. After
  changing `engine/_settings.py` or `areas/vpn`, look at the packets too, not only at the tests.
- **Delete only when you are certain.** If the result of a tracker's `owed_seeds` is not clear, it must raise an error,
  not return nothing: an empty result means that everything may be deleted.
- **`pop_alerts` frees the earlier events.** Never keep a reference to an event, only data copied from it.
- **Logging in to a tracker uses the HTTP client directly**, not `_get`: this way a login page never starts another
  login.
- **Port 0 cannot be used in tests**: on Windows the port given for TCP may be taken on UDP. Use `listen_address` from
  `tests/swarm.py`.
- The format of the playback links (`playback/_links.py`) and the shape of the URLs are a promise to the outside:
  players store them.

## Git

Conventional commit messages in English (`feat:`, `fix:`, `docs:`, `test:`, `chore:`), one topic per commit.
