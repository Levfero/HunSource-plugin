---
title: Playback and preloading
description: How videos start while downloading, partial season-pack downloads, preloading, and the Downloaded catalogue.
---

HunSource does not transcode video: it sends the exact file from the torrent to your player while continuously fetching the upcoming pieces in the background.

## Playing while downloading

When you pick a result in your player, the server does not wait for the download to finish:

1. It immediately fetches the start of the video file and its **very end** (many players read the index from the end of the file; without it, startup is slow or seeking fails).
2. It always requests **32 MiB ahead** of your playback position from peers.
3. If you **seek ahead** to minute 45, the download window jumps straight there and continues from that point.
4. When you **pause** or leave, the server keeps seeder connections open for 1 minute (in case you resume), then switches to pure seeding.

**Example:** a 25 GB 4K movie with plenty of seeders starts playing in 3–5 seconds, even when only a few dozen megabytes are on disk.

## Downloading only what you watch

By default, HunSource downloads **only the single file** you started from a torrent.

**Example:** you play Season 2, Episode 5 from an 80 GB full-season pack. It does not take up 80 GB on disk — only that ~3.5 GB episode (plus its Hungarian subtitle file) is downloaded.

There are two exceptions:
- **Tracker rules:** some trackers (such as Majomparádé) require downloading the whole torrent. For those, the server downloads the full pack automatically.
- **Manual choice:** you can also turn on **Always download the whole torrent** per tracker on the **Trackers** page, or **Download everything** for a single torrent on the **Torrents** page (for example to build upload ratio).

## Preloading for the next episode

While watching a series, once the current episode has finished downloading to disk (and you are genuinely watching it, not just peeking), the server automatically starts preloading the beginning, the end, and the Hungarian subtitles of the **next episode from the same season pack**.

- It stays out of your way because it only starts once the current episode is completely on disk.
- It never starts a separate torrent (so it never adds extra seeding obligations).
- When your player switches to the next episode, it starts right away without buffering.
- On by default, and can be toggled per user under **Stream list → Preloading** (**Preload next episode**).

## Download indicators on results

What is already on the server always appears at the top of the stream list — **even if another family member downloaded it earlier**.

| Marker on the card | What it means |
| :--- | :--- |
| **⚡ Downloaded** | The whole video file is on disk. Starts instantly, needs no torrent traffic, and does not count against your [storage limit](../family/#storage-limit). |
| **⬇️ 42%** | The video file has been started; this percentage of it is currently on disk. |
| **🕒 Used last time** | You watched the previous episode from this torrent, making it easy to continue a season from the same release. |

## “HunSource – Downloaded” catalogue

HunSource also offers two browseable rows in Stremio and Nuvio (**HunSource – Downloaded** for movies and series). They list **all movies and series currently downloaded or started on the server**, most recently watched first.

- **Why is it useful?** Everyone in the household can immediately see which titles are already cached on the server and play them right away without using their storage quota.
- **Where to set it:** off by default; enable it under **Stream list → Downloaded content** (**Show downloaded and started titles in a separate row**). If you added the add-on before this existed, add it to your player again once so the new row appears.
- For accounts with an **age limit**, this row stays empty for safety.

## Parallel playback and watch history

Several devices can play at the same time — even the exact same movie in two rooms (the server downloads each piece once and serves it to both players).

![Live playbacks and watch history on the Playbacks page](../../../images/en/playbacks.webp)

Administrators can see who is watching what live and their playback progress on the **Playbacks** page, along with the watch history of the past six months (**Recently** card). The history list stays compact with internal scrolling and can be filtered by file/torrent name, user, or time period (last 24 hours, 7 days, or 30 days). Playback links never expire, so the *Continue Watching* list in Nuvio and Stremio keeps working even weeks later.
