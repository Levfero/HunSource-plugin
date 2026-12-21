---
title: Family and age limit
description: A user for everybody, and an age limit for children.
---

## Everybody has their own

You can add others on the **Users** page. Everybody has an address, a stream list and a history of their own; the tracker accounts are shared.

| | What they can do |
| :--- | :--- |
| **Without a password** | only use their own address in the player |
| **With a password** | log in, and set their own stream list |
| **Administrator** | see and change everything |

The easiest way: add them without a password, and copy their address into their player. If your player has several profiles, each can have a different address.

## Age limit

On the card of the user you can choose 6, 12, 16 or 18 years. It needs a [TMDb key](../setup/#2-tmdb-key).

![Age limit on the Users page](../../../images/en/users.webp)

- The **Hungarian rating** counts. Without one, the German, Dutch, French, British or American, in this order.
- **What has no known rating is refused.** This happens mostly with old movies.
- Searching the trackers by name is not possible with a limit, because the name of a torrent does not tell who it is for.
- The user cannot change this, even with a password.

The player may still show the page of other movies. If you do not want that either, set a limit in the [catalogue](../catalogue/#for-children) as well.

:::note
What was started before the limit was set can still be continued with the link that the player remembers.
:::

## How many can watch at once?

**Most playbacks at the same time** sets a limit for each user. The server can handle several; your internet connection is what limits it.

## Storage limit

The **Users** and **Player** pages always show how much space each user's torrents take (**Used storage**). With **Storage limit (GiB)** you can limit how much space a user may use:

- **On whole-download trackers** (or torrents set to download everything) the entire torrent counts; otherwise what has been downloaded counts.
- **What is already downloaded** (even if another user downloaded it) does not count against the limit and can always be played.
- Results that do not fit in the remaining quota are hidden in the player, with a ⚠️ line showing how much space is left.
- Once the tracker no longer requires seeding a limited user's torrent, the daily cleanup frees it without waiting for the usual keeping period.

## Allowed trackers

By default every user can use all configured trackers (**All configured trackers**). When turned off, you can pick individually which trackers that user may search and download from.
