# Decisions

A short section for each decision: what it is, and why. When a decision changes, rewrite its section; the history is in
Git.

## A new codebase with the same technology

What had to change in StremHU Source was its structure, not its language: 24 of its 33 modules formed a single dependency
cycle. Python, FastAPI, libtorrent and SQLite have proven themselves, and keeping them lets us carry over what was learned
about how things work.

## One process

One process can serve a household. A separate download process would need messaging, state synchronisation and a second
startup order, with nothing gained. The server is `uvicorn`.

## Python 3.13

libtorrent 2.1.3 has prebuilt wheels up to 3.13; for 3.14 it would have to be compiled.

## httpx2

The successor of `httpx`. Starlette's test client already reports the old one as deprecated.

## Module boundaries checked by a tool

A rule that is only written down wears off over time. `import-linter` reports an error when an area reaches into another
one, when a dependency cycle would form, or when a new area has no place in the order.

## A torrent is only added to the engine when it is read

Without a wanted piece, libtorrent introduces itself as upload-only, and the seeders disconnect. Because of this, playback
did not start after the HEAD request that players commonly send. For the same reason `close_redundant_connections` is
turned off: the connections are still there after pausing or seeking. Both have tests.

## Re-adding the torrent to switch between watching and seeding

libtorrent does not reconnect to seeders it once let go of on a "finished" torrent; in the previous project this caused
120-second stalls. Removing the torrent and adding it again gives a clean start. This one operation covers continuing after
a restart, letting the seeders go, and recovering lost connections.

## A separate folder and state file for each torrent

The same release on two trackers can be two different torrents with the same name. In a shared folder they would write each
other's files, and deleting one would take the data of the other. The state is a file rather than a database row because it
is libtorrent's own, self-contained format, and damage to it affects a single torrent only.

## Deleting takes the tracker's word

The tracker keeps the record of what has to be seeded, so its list decides, not our own measurements. If the list cannot be
read, nothing is deleted. For three days nothing is deleted even if the tracker requires nothing: a new download may show
up on the list late. The storage limit cannot override any of this; a full disk is the lesser problem.

## Signing off from the trackers before shutdown

When libtorrent destroys a session, it waits up to 5 seconds for the trackers while holding the GIL. So the engine pauses
the session first, and follows the events to see when every tracker has responded.

## Playback links never expire

The "Continue watching" list of Stremio and Nuvio uses the stored link even weeks later. A link is only worth anything
together with the user's API key. The format matches that of StremHU Source, so with the same signing key the old links can
be read as well.

## No database migrations until the first release

The tables are created at startup. A migration tool is needed before the first release whose data has to be kept.

## Tracker passwords are stored in readable form

Logging in takes the original password, and encrypting it with a key stored next to it would only look like protection. The
data folder is what has to be protected.
