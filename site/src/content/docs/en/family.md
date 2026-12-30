---
title: Users, age limit and limits
description: Separate accounts for everyone, age limit for children, concurrent streams, storage limits and allowed trackers.
---

## Everybody has their own

You can add others on the **Users** page. Everybody has an add-on address, a stream list and a watch history of their own; the tracker accounts are shared.

| | What they can do |
| :--- | :--- |
| **Without a password** | only use their own address in the player |
| **With a password** | log in, and set their own stream list |
| **Administrator** | see and change everything |

**Example:** when sharing with children or parents, simply add them without a password and paste their add-on address into the player on their TV or phone. If a player (such as Nuvio) supports multiple profiles, each profile can use a different address.

The cards of the users are closed by default: next to the name you see when they last watched anything (**Last active**). Click on the line to see the address of their add-on and all of their settings.

## Age limit

Open the card of the user, and choose `6`, `12`, `16` or `18` years. It needs a [TMDb key](../setup/#2-tmdb-key).

![Age limit, storage limit and allowed trackers on the Users page](../../../images/en/users.webp)

- The **Hungarian rating** counts. Without one, the German, Dutch, French, British or American, in this order.
- **What has no known rating is refused.** This happens mostly with old or rare titles.
- Searching the trackers by name, browsing the *HunSource – Downloaded* catalogue and using Torznab are disabled with an age limit, because a torrent's name alone does not tell who it is for.
- The user cannot change this, even with a password.

The player may still show the page of restricted movies (it just gets no playable streams for them). If you do not want those titles to show up at all, set a limit in the [catalogue](../catalogue/#for-children) as well.

:::note
What was started before the limit was set can still be continued with the link that the player remembers.
:::

## How many can watch at once?

**Most playbacks at the same time** limits how many videos a user may stream concurrently.

**Example:** setting `1` or `2` for a guest user keeps them from saturating your server's bandwidth across several devices at once.

## Storage limit

The **Users** and **Player** pages always show how much space each user's torrents take (**Used storage**) — even when no limit is set. With **Storage limit (GiB)** you can cap how much space a user may occupy:

- **On whole-download trackers** (or torrents set to download everything) the entire torrent counts; otherwise what has been downloaded counts.
- **What is already downloaded** (even if another user downloaded it) counts as **0 GiB** and can always be played, even when the quota is full.
- Results that do not fit in the remaining quota are hidden in the player, with a `⚠️` line showing how much space is left (otherwise the **💾 HunSource** card at the bottom of the results always shows their remaining quota).
- Once the tracker no longer requires seeding a limited user's torrent, the daily (or manual) cleanup removes it without waiting for the usual keeping period so their space frees up quickly. If somebody else is watching it at that moment, the server waits until they finish, and deletes it after that.

**Example:** Bela has a `50` GiB limit. Starting a 4 GB episode from an 80 GB pack on a partial-download tracker only counts 4 GB. Starting a 40 GB pack on a whole-download tracker immediately reserves 40 GB — leaving 10 GB, so new movies larger than 10 GB stay hidden until an older download is cleaned up.

## Allowed trackers

By default every user can use all configured trackers (**All configured trackers**). When turned off, you can pick individually which trackers that user may search and download from.

**Example:** if you want to keep a tracker with strict ratio or seeding rules for yourself, simply uncheck it on other family members' cards. The restriction applies everywhere (Stremio, Nuvio, Kodi, catalogues, playback, subtitles and Torznab), and disallowed trackers are omitted from the status card at the bottom of their stream list as well.

If the server has [TorBox](../torbox/#users-without-a-tracker), they still get what TorBox already has of the results of disallowed trackers. These start no download, and it can be turned off for each user.
