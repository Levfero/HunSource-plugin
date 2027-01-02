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

## What several places need is written once

The same few lines tend to appear wherever they are needed, and then only some of them get the next fix. These have one
home:

| What | Where |
| :--- | :--- |
| starting, ending and repeating work in the background | `core/tasks.py` |
| anything kept in memory, with its limit | `core/cache.py` |
| saving or changing a row | `Database.save` and `Database.change` |
| GiB, and sizes as people read them | `core/sizes.py` |
| what a user gets for a video, and why not everything | `adapters/results.py`, for every player |
| fields, forms and questions of the pages; filters of the lists | `web/src/ui.tsx`, `web/src/filters.tsx` |

Some things only look alike, and stay apart:

- **The language tables** of Kodi, Torznab, StremHU Source and the cards. Each belongs to an outside format, and they change
  for different reasons.
- **The two lists of language names** in `_names.py` and `_tracks.py`. Two letters may be a word of a title in the name of a
  torrent, but not on its details page.
- **The routers with many parameters.** A single object with every area in it would be shorter, but it would hide what a page
  really uses.
- **`Engine`**, although it is long. Adding, reading and re-adding a torrent share the same locks, and splitting them up would
  spread the hardest part of the program over several files.

## Discovery has a front, and parts behind it

Tracker accounts (`_accounts.py`), stored torrents (`_library.py`) and searching (`_service.py`) used to be one class. They
change for different reasons, so each has its own module. The rest of the program still only knows `Discovery`: who asks
for a torrent does not have to know which part answers.

## A torrent is only added to the engine when it is read

Without a wanted piece, libtorrent introduces itself as upload-only, and the seeders disconnect. Because of this, playback
did not start after the HEAD request that players commonly send. For the same reason `close_redundant_connections` is
turned off: the connections are still there after pausing or seeking. Both have tests.

## Peers are called over TCP first

libtorrent calls a new peer over uTP first, and has no setting for the order. If the peer only speaks TCP, like rTorrent on
many seedboxes, it notices that after 3.5 seconds, and playback waits all that time if no other seeder is there. A shorter
timeout still costs 1.5 seconds. Of 74 peers of public Linux torrents that could be reached, 47 only answered over TCP, and 4
only over uTP. For the sake of these few, uTP is also tried when TCP has brought no data for ten seconds, until the data
comes (`TorrentSession.call_over_utp`). It has no setting of its own: nobody could tell when to change it.

TCP was also faster with a real film whose seeders mostly took uTP: the first data came just as soon (0.4 seconds), but the
first 32 MiB in 4.6 seconds instead of 7.9 (medians of six starts each, in turns).

Requesting less ahead at the start is no clear gain, so that has not changed. Measured with slow and fast seeders and a delay
of 80 ms: with pieces of 16 MiB everything came about a second earlier, but with pieces of 4 MiB the first one half a second
earlier, and the first 32 MiB two or three seconds later. The size of the pieces is decided by whoever made the torrent.

## Peers that turned us away are called every second, but only while a viewer waits

libtorrent first calls a peer without encryption. A seeder that insists on it closes the connection, and is only called
again, now encrypted, when the retry time is over. With the usual five seconds, such seeders delivered the first 32 MiB in
8.2 seconds, with one second in 4.3.

A peer that has no free slot closes the connection in the same way, though. With one second for good it was called 40 times
in 40 seconds instead of 10, and seeding goes on for weeks. So the quick retries only begin when a viewer has waited a
second for a piece, and end when it arrives, or when uTP is tried (`TorrentSession.hurry`). This also finds a seeder sooner
that was full at first: one that got a free slot after eight seconds delivered after 8.5 seconds instead of 13.5.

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
read, nothing is deleted. The storage limit cannot override any of this; a full disk is the lesser problem.

A new download may show up on the list late, so a torrent that is not there may only be too new. If it has been on the list
since it was last watched, its absence means that it is settled, and it may go a day after watching. If it has never been
there, three days have to pass. Watching it again starts this over, because something new may be downloaded from it.

nCore also has a full list, with a dash instead of the time left where nothing is owed. A torrent with a dash there counts as
having been on the list, so it does not have to wait three days. What is owed is still read from the short list: the full one
only ever confirms that something is settled.

Deleting happens once a day, at a set hour, and the trackers are asked again right before it. Changing the settings never
deletes anything on the spot, so there is time to change them back or to keep a torrent.

By default a torrent only stays as long as it has to be seeded, because most disks are small. It used to be 14 days after it
was last watched; servers from before the change keep that until somebody chooses something else.

A torrent belongs to whoever started it. If that user has a storage limit, it goes as soon as it is settled, even if others
have watched it since. Only a playback that is still going on holds it up, and it is deleted right after that, not a day
later. A paused player often closes its connection, so half an hour without reading counts as the end.

## A wrong episode is worse than a missing one

Anime episodes are numbered by season or from the beginning of the series, and catalogues do not always agree. A number
is only used where it cannot mean something else: not in the folder of another season, and a number within a story arc
only if the torrent is about that arc. For anime, the number comes from a catalogue of anime; adding up the length of
the seasons is the fallback, because it is sometimes off by one. The first OVA of a series may be S00E07 on IMDb, so for
anime the number after "OVA" is compared to the one in the catalogue of anime. Torrents found by name must have the
title in their name. For a series, no other word of a title may follow it there: "Dexter: Original Sin" is not "Dexter".

The names of movies usually have the year, but many real ones do not, e.g. "The.Wild.Robot.2160p", so it cannot be required.
Without a year, a title of one or two words has to stand in the name as a whole: "Freaks and Geeks" is not "Freaks". Longer
titles are hardly ever a part of another one. A number after the title is another part: "Shrek 2" is not "Shrek". What has a
season in its name is not a movie, even if the title of an episode is the same, unless that is the title: "Open Season 2".

Remakes have the same title, e.g. the British and the American "The Office", so what a tracker lists under another IMDb
identifier is left out as well. If no catalogue knows the identifier of what is wanted, there is nothing to compare with. Then
a viewer only gets torrents without an identifier, and Sonarr and Radarr get all of them: they are told the identifiers, and
choose by themselves.

## Loading in advance is an ordinary read

The preloader reads the file through the engine like a player does, and throws the result away. The engine has no separate
priorities for it, so reconnecting, time limits and cleanup work the same way. To stay out of the viewer's way, the next
episode is only loaded when the current one is on the disk up to its end. It never starts another torrent, because that one
would have to be seeded too.

## Subtitles only for the torrent being watched

A subtitle made for another release is out of sync, so without knowing what is being played the answer is an empty list, not
a guess. Borrowing from another torrent is off by default: that torrent has to be seeded too. It is never done on trackers
where the whole torrent has to be downloaded.

## Subtitles are converted while they are being read

Animated signs can make an ASS file tens of megabytes long. Only the resulting WebVTT is kept in memory, and the event loop
gets regular turns, so a conversion does not interrupt other viewers.

Songs in these files are generated: every word, syllable or letter is an event with its own place, often one for each frame.
Without the styling they would cover the screen, 332 at once in one real file. `_pieces.py` puts the lines together by the
places, and leaves out what only repeats a part of a line.

## The languages of a torrent are only asked for once

The technical details of a torrent do not change, so they are stored in the database for good. A search asks for the ten best
results at most, and does not wait long for them. Where the details say nothing, the name and the category decide.

## Old search results are better than waiting

For a day after they expire, stored results are shown at once and refreshed in the background. If they do not contain the
requested episode, the search waits for fresh ones: the episode may have come out since.

## The results that are opened first

What is in a torrent is only certain from its `.torrent` file, and downloading hundreds of those would be slow and a burden
for the trackers. So a search opens at most 40 from each. A long series may have more than that, one for each episode, so
the names in the list of the tracker decide which come first. The name is only a guess: it puts a torrent behind the others,
but does not leave it out if there is room.

The list of a tracker is not complete either: about a hundred results are asked for, those with the most seeders. If the
episode is not among them, the next search is by its name and its number from the beginning of the series ("One Piece 880").

## Catalogues may be silent

Identifiers are looked up in Cinemeta, Kitsu, TVmaze, Wikidata and, with a key, TMDb. They complement each other, so if one
does not answer, the search goes on without it. They only learn what is being looked up, nothing about the user.

## Signing off from the trackers before shutdown

When libtorrent destroys a session, it waits up to 5 seconds for the trackers while holding the GIL. So the engine pauses
the session first, and follows the events to see when every tracker has responded.

## The cards speak the template language of AIOStreams

What a result looks like is a template of the user. Instead of inventing a language for it, we follow the one that many already
know from AIOStreams, so the templates made for that work here too. It was written from its public description: the code and
the built-in templates of AIOStreams have the AGPL license, so neither may be copied here. Users can load them from a file.

There is one implementation, on the server, and the page asks for a preview while the user is typing. Whatever starts like an
expression has to be a correct one, otherwise the template cannot be saved; this also means that nothing has to be read twice.
Fields we know nothing about stay empty, and the page lists them. Our own cards are templates as well, the default included.

## Playback links never expire

The "Continue watching" list of Stremio and Nuvio uses the stored link even weeks later. A link is only worth anything
together with the user's API key. The format matches that of StremHU Source, so with the same signing key the old links can
be read as well.

Only the `.torrent` file behind a link is not kept forever. After 90 days in which no search has found it and nobody has
played it, it is deleted, unless its torrent is still on the disk. Opening the title from the list brings it back.

## The database does not wait for the disk

A search may note something about each of its results, and each note is a change of its own. If SQLite waited for the disk
every time, 40 results would take seconds on a memory card or a hard disk. So it only does that when it tidies up its log
(`synchronous=NORMAL`). A power cut may lose the changes of the last moments, but it cannot damage the database, and a
crash of the program loses nothing. Saving the results together would only have helped with new torrents.

## Database changes are numbered steps

There is already data worth keeping, so a change to an existing table is an SQL step in `core/migrations.py`, and SQLite
itself remembers how many of them have run. They run in one transaction: a failed update leaves everything as it was. A
separate migration tool would be more than a single SQLite file needs.

An earlier version cannot read the changed database, so a backup is made right before the first step (`core/backup.py`). A
backup is an ordinary ZIP file. It is put back from the command line, because the server must not run in the meantime.

## Settings belong to the browser, not to the environment

Only what has to be known before the start is an environment variable. Everything else is stored in the database and takes
effect at once. A setting that could be given in both places would raise the question of which one is valid.

## The address comes from the request

It used to be a setting, and a wrong one was hard to notice: everything worked until a player tried to open a link. The
server cannot know its own address from inside a container, but whoever asks does.

## HTTPS at home uses a certificate that everybody knows

Nobody issues a certificate for 192.168.1.10. A free service has one for names that lead to local addresses, and gives its key
to everybody. It does not prove who the server is, but it satisfies players that insist on HTTPS, and needs no setup. Whoever
wants more can use a free name, their own certificate or a reverse proxy.

## The certificate client is our own

Let's Encrypt's library brings four more packages, and is synchronous. What we need from the protocol fits in one short file:
one name, proved with a DNS record, so the server does not have to be reachable from the internet. It was tried against
Pebble, the test server of Let's Encrypt, which refuses requests at random to find careless clients.

Signing needs `cryptography`, because Python itself cannot do it.

## The VPN is an ordinary program, and the torrents do not know another way

WireGuard in the kernel needs extra rights for the container. `wireproxy` runs with none, and gives libtorrent a SOCKS5 proxy
instead. StremHU Source had measured which settings keep libtorrent from going around it; they are in `engine/_settings.py`,
and were measured again here.

There is no switch that reacts to a lost connection, because such a switch may be late or fail. The engine is simply never
told about the direct connection while the VPN is on. For the same reason unreadable VPN settings count as turned on.

The price is that peers cannot connect to us, and uTP is turned off.

## Moving in links the files instead of copying them

The old server kept every download in one folder, this one gives each torrent its own. A hard link gives the same data a
second name: no time, no space, and the old server still finds everything in its place. It only works within one volume, so the
data folder of the old server becomes the data folder of this one.

Passwords are not taken over, because checking them would need the old server's hashing library forever. Everybody can be
given a new one in a moment.

## A web interface with few packages

React, because the old interface was made with it too. Apart from that only a query library and a typed API client: no
component library, no styling framework, no router. The browser already has dialogs, form validation and dark mode, and
every package less is one less to keep up to date.

The icons are a few lines of our own (`icons.tsx`) for the same reason. The puli is a picture with a transparent background:
it greets at the login, keeps the viewers company on the page of the playbacks, and answers the question marks on the cards.
What the picture expresses is always written down as well.

## Hungarian texts are the keys of the translations

The texts stay where they are used, so the code can be read without looking anything up, and there are no names to invent.
A missing translation is a type error on the pages and a failing test on the server. Changing a Hungarian text also means
changing its key, which is a good moment to check the translation. A server text remembers its template and its values, so
the adapter can still translate it: only there is it known who is asking.

The pages remember their language in the browser, because it also matters before logging in. What the player shows is a
preference of the user: players do not tell which language they use. Nothing is guessed from the browser's own language, the
default is always Hungarian.

## Changes need a header of our own

For a browser every port of an address is the same site, so `SameSite` does not protect the server from another program on
the same machine. Other pages can only add their own header to a request after asking, and the server says no.

## Only the viewer can let a web page reach the home network

A player that runs in the browser, such as web.nuvio.tv, is a page of the public internet, while HunSource usually has a
private address. Chrome and Edge keep the two apart until the viewer allows it (Local Network Access), and no header of ours
can answer instead of the viewer. The earlier plan, in which the server could (Private Network Access), was given up. Nuvio
calls the add-on from a shared worker, where the browser cannot even show its question, so the viewer has to open the settings
of the site. The user guide tells how. All that such a player needs from us is `Access-Control-Allow-Origin: *`.

## The first visitor becomes the administrator

A code from the log would be safer, but harder for those who are not at home in a terminal. The page can only be used until
there is an administrator. A user from before the interface keeps their add-on if the administrator gets the same name.

## Where only a person can log in, the server goes on with the browser's session

The login form of some trackers has a test that tells people from programs. We do not try to get around it: the user logs
in with a browser, and gives the server its cookie. On any tracker this is the fallback for when the password is refused,
by the site or by a protection in front of it; where a password can never work (`Tracker.needs_cookie`), it is not even
tried, because many refused logins may lock the account out. Sites may tie a session to the browser, so the server also uses
the name of the browser in which the cookie was entered. A cookie only counts if the site then gives a page that needs a
login, and, where we know its sign, one that shows a logged-in user (`Tracker.sign_of_login`); maintenance or a protection
must not be taken for success. The site may replace the cookie at any time, so the latest one is saved, but only after a page
that a logged-in user gets.

## Tracker passwords are stored in readable form

The same goes for the keys of the VPN. Logging in takes the original password, and encrypting it with a key stored next to it would only look like protection. The
data folder is what has to be protected.

## What has no known age rating is refused

A user with an age limit is usually a child, so a missing rating, a failing catalogue and a missing TMDb key all mean no.
`Discovery.find` asks for the limit as a required parameter: an adapter for a new player does not work until it passes it on.
Where only the name of a torrent is known (the search from the player, Torznab, the .torrent files), nothing can be rated, so
those are closed.

TMDb is the only source. Wikidata was tried as well, and has no ratings for series. The marks of six countries are understood,
the Hungarian ones first, because the rest of the world rates too differently to be mixed.

## Mistakes are caught by tools, and the tools are updated by Dependabot

`scripts/check.py` is the only list of checks; CI just calls it, so nothing fails there that could not be seen before. Rules
are chosen for the mistakes that we have made or could make: mixing times with and without a time zone, for example, once made
every stream list fail. Rules that only prefer another style stay off.

The actions of the pipeline are pinned to a commit, and new releases of anything wait a week, because stolen packages are
usually found within days. Security updates do not wait.

## The server keeps its own log

The page of the log shows everything that the console of the container does. Reading it from Docker would need Docker's
socket, which gives full control over the computer. So the same lines go to the console, to a file in the data folder (two
files of 2 MB at most, easy on the memory card of a Raspberry Pi) and to the memory.

Our own lines are written without secrets. The lines of other packages are cleaned with patterns. The text of an unexpected
error could contain anything, so only its name and the places in the code are kept, except for a few kinds that only talk about
the program itself.

## TorBox is an addition, never a condition

With a key, a torrent that TorBox already has is read from there. It is asked for by its info hash, so the tracker is not
involved, nothing has to be seeded and nothing is stored. Any failure means that TorBox has nothing: it is left alone for a
minute, and the torrent takes over, even in the middle of a video.

This is decided for each video and not for the torrent, so the other episodes of a season pack can come from TorBox while the
torrent is on the server. Only a video that is whole on the server is played from there, and one that was begun from the
torrent is finished from there. TorBox sometimes lists a torrent that it cannot serve, and it takes seconds to find that out:
the viewer must not have to wait for it at every jump.

What TorBox has needs no seeders, so in the stream list it counts as if nothing had more of them, and a minimum of seeders does
not hide it. Users who care more about something else can put that first, or use TorBox as a criterion of its own.

The video goes through the server instead of redirecting the player. Only so can the torrent take over, and the history and the
limits work for it as for everything else. The price is that watching from outside still uses the upload of the home network.

A tracker that is not allowed for a user means that nothing may be downloaded or seeded there because of them. Playing from
TorBox does neither, so such trackers are searched for them too, and what TorBox has is shown. This is a right of its own
(`uses_cloud`), on by default. The rule is in two places on purpose: `adapters/reach.py` decides what is shown, and
`Playback.open` what is served, because players keep old links. For these users even a torrent on the disk is read from TorBox,
otherwise their playback would upload under the account of a tracker that they may not use.

What TorBox lacks is given to it. It downloads that from the tracker, and then every user of TorBox can play it from there.
Once there is a key this is on for every tracker, because TorBox can only have what somebody has given to it. It has a price:
TorBox needs the `.torrent` file with the key of the tracker account in it, and the tracker counts its download as ours, always
the whole torrent, which has to be seeded too. So the card tells this before the key is saved, and any tracker can be excluded.
Without the key the tracker would not answer. Uploading the video itself from our server would need a public address, and
TorBox would not store it under the info hash of the torrent, which is how everybody finds it.

So there must not be more uploads than necessary. A torrent is only given to TorBox when somebody is really watching it, by the
same rule that starts loading the next episode. Before that TorBox is asked once more, and what is on the list of the account in
any state is left alone. TorBox sometimes downloads a torrent completely and then fails to process it, as it did with three of
our first four: trying again would have cost another download each time. Deleting a torrent from that list is how somebody can
ask for another try.

A torrent of many files may become a single ZIP there, and nothing can be played from that. According to TorBox this starts at a
hundred files, and `allow_zip` can forbid it, but a pack of a thousand became one all the same, after a whole download. The
largest one seen there file by file has 491, so torrents of 500 files or more are not given to it. What is only there as a ZIP
is larger than the torrent: this is how it is recognised, and then it counts as if TorBox did not have it.

There is one key for the server, given by the administrator, like the tracker accounts.

## The user guide is a static site in the repository

It changes together with the program, so it lives next to it, and its checks fail if a link is broken or a page is missing in one
of the languages. Starlight gives search, two languages and a layout for phones without code of our own. VitePress was tried first,
but its stable release depends on a version of Vite with a known critical vulnerability.

The guide is written for a Linux server that is always on, because that is what the program is for; Windows has its own page.
