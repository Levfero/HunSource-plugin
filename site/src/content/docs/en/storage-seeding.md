---
title: Seeding, storage and cleanup
description: Hit and run protection, keeping policies, on-demand cleanup, the Torrents page, bandwidth limits and backups.
---

HunSource takes care of your tracker accounts: whatever you have watched keeps seeding after a restart, and the server only deletes on its own what it is sure no longer has to be seeded.

## Hit and run protection

Rather than guessing with a local timer, the server **checks each tracker's own hit and run list**:

- **What the tracker still requires is never deleted automatically** — not even when the global storage limit is exceeded.
- **If a tracker does not answer** or its list cannot be read, **nothing from that tracker is deleted** until a valid answer arrives again.
- **3-day safety window for unlisted downloads:** a new download can appear on the tracker's list with a delay.
  - Once the torrent has appeared on the tracker's list (or shows as settled on its completed list, as on nCore and HunTorrent), the next daily or manual cleanup can remove it as soon as seeding (and your keeping period) is over.
  - If it has never appeared on the list yet, it is kept for **3 days** regardless, so it is never removed too early.
- If you want to turn off this check for a specific tracker at your own risk, you can do so under **Trackers → Hit and run**.

## Keeping torrents and daily cleanup

Under **Server → Storage**, you decide how long torrents stay after seeding is no longer required:

![Storage, daily cleanup and backup on the Server page](../../../images/en/server.webp)

| Setting | How it works | Good when |
| :--- | :--- | :--- |
| **Only as long as it has to be seeded** | The default. Deleted on the next daily or manual cleanup once the tracker releases it (and nobody is watching it). | You have limited disk space (e.g. a 128–256 GB SSD). |
| **For this many days after it was last watched** | Keeps titles around for the given time (e.g. `14` days) for rewatching or finishing later. | Everyday home use. |
| **Until I delete it myself** | Only deleted automatically if a global storage limit is also set. | You have a large NAS and want to keep a library. |

A server installed before this became the default keeps its `14` days after an update, until you change it.

Two more settings live here:
- **Most space it may use (GiB):** if all torrents together exceed this limit, cleanup deletes the least recently watched, settled torrents even before the keeping period ends until usage drops below the limit.
- **What somebody is watching is not deleted.** If its time comes during the cleanup, the server waits for the end of the playback, and deletes it after that. It does not disappear during a pause either: playback counts as finished when nobody has read the torrent for half an hour.
- **Time of the daily cleanup:** `04:00` by default. If the server was off at that hour, it makes up for it 10 minutes after the next start.

**Example:** with `14` days and a `200` GiB global limit, movies normally stay for two weeks, but if a busy weekend brings disk usage to 240 GiB, the 04:00 cleanup removes the oldest settled movies until usage is back under 200 GiB.

## Cleaning up on demand

You do not have to wait until 04:00: clicking **Clean up now** (available both under **Server → Storage** and on the **Torrents** page) runs the exact same check immediately.

- It checks the trackers' hit and run lists the same way and **never deletes** torrents that still have to be seeded or are marked **Keep it**.
- Next to the button it immediately reports how many torrents were deleted (or that nothing could be deleted).

## Managing the Torrents page

At the top of the **Torrents** page you see what takes up the disk and how much is free, next to a chart of the download and the upload since you opened the page.

The tabs above the list filter it. Each tells how many torrents belong there (while you search, how many were found); the empty ones are not shown:

| Tab | What is in it? |
| :--- | :--- |
| **All of them** | Every torrent. |
| **Still has to be seeded** | What the tracker still requires. |
| **Not known yet** | What the tracker has not told about yet. |
| **Deletes itself** | What does not have to be seeded any more, and the cleanup deletes once its retention time is over. If you have turned off **Hit and run** for a tracker, its torrents are here too. |
| **Can be deleted by hand** | What does not have to be seeded any more, but is not deleted by its age, because no retention time is set. If the storage limit of the server is reached, the cleanup deletes some of these too. |
| **Keep it** | What you have excluded from automatic deletion. |
| **Active now** | What is being watched, downloaded or uploaded right now. |

Below the tabs you can search by **name, tracker or user**, and sort.

![The Torrents page with the storage, the traffic, the tabs and search](../../../images/en/torrents.webp)

In a row you see:
- **Ring:** how much of it is downloaded.
- **Tags:** the name of the tracker, how much was downloaded (**↓**) and uploaded (**↑**), and the speed while it is moving. What was downloaded is red while it is downloading, yellow if only what you have watched is there, and grey if all of it is.
- **Timeline:** the white mark is the present, the yellow part is the seeding that is left, and the green part is how long it stays after that. If the tracker has not told exactly how long it has to be seeded, the bar has one colour until the earliest deletion.
- **Uploaded back:** the thin bar at the bottom. 100% means that you have uploaded as much as there is of it on the disk.

Clicking a torrent opens three tabs.

**Overview:** when it was last watched, until when it has to be seeded, and when it is deleted at the earliest. The end of the seeding assumes that the server keeps running.
- **Keep it:** excludes the torrent from automatic deletion permanently.
- **Delete:** if the tracker still requires seeding (or cannot confirm), the server warns you first and only deletes after a second confirmation (**Delete anyway**).

**Files:** the files of the torrent, each with how much of it is downloaded.
- **Download everything:** downloads all files in the torrent (e.g. an entire season pack), not only the watched episode. Handy when you want to upload more and improve your ratio.

**Details:** how much was uploaded back, ratio, seeding time, who started it, connected seeders and downloaders, and what the tracker answers.

## Bandwidth and connections

Under **Server → Torrent traffic**, you can keep torrent traffic from saturating your home network:

- **Download / Upload (Mbit/s):** leave empty for no limit. *Example:* on a 100 Mbit/s upload line, setting `80` Mbit/s (~80%) keeps video calls smooth while seeding. Remember: 8 Mbit/s ≈ 1 MB/s.
- **Number of connections:** `300` by default. If a lightweight home router slows down under many connections, lower this to `100`–`150`.
- **Connecting to the other downloaders:** port (`6881` by default), UPnP, encryption, and uTP. Forwarding port `6881` (TCP and UDP) on your router lets more peers connect to you for faster uploads. *(When the [VPN](../https-vpn/) is on, these do not apply — all torrent traffic goes through the tunnel.)*

## Backups and log

- **Backup** (**Server → Backup**): the server makes a daily ZIP backup (and before every database upgrade) containing users, settings, tracker accounts, history and certificates (downloaded videos are not included). The last 7 days are kept, and **Back up now** creates one immediately. See [Everyday use](../usage/#backup) for restoring.
- **Log** (**Log** page): searchable, filterable (**Only errors and warnings**) and downloadable. Passwords, cookies and API keys are never written to it.
