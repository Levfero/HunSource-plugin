---
title: TorBox
description: Torrents that TorBox already has start from there at once.
---

[TorBox](https://torbox.app) is a subscription service that downloads torrents on its own servers. HunSource is complete without it; if you have a subscription, it is used like this:

| The video is… | Where does it start from? |
| :--- | :--- |
| on your server, or you began to watch it from there | your server, as before |
| on TorBox | TorBox: it takes no space, and does not have to be seeded |
| on neither | the tracker, as before, and [TorBox downloads it too](#what-torbox-does-not-have-yet) |

This is decided for each video: if one episode of a season pack is already on your server, the others can still come from TorBox.

What starts from TorBox is marked with **⚡ TorBox** in the stream list. When sorting by the number of seeders these come first, because they start at once; it can also be a criterion of its own on the [Stream list](../stream-list/) page. If TorBox gets stuck, the rest of the video comes from the torrent.

## Good to know

- Of what TorBox has, it only gets the identifier, and nothing about your tracker account. Of what it does not have, it gets [the key of your account too](#what-torbox-does-not-have-yet), unless you turn this off for that tracker.
- What you watch from there also appears in the list of your TorBox account. You can delete it there at any time.
- The traffic of TorBox does not go through the [VPN](../https-vpn/), because it is not torrent traffic.

## Turning it on

1. Subscribe to TorBox. The free plan is not enough, because it has no API.
2. Copy your API key from the settings of TorBox.
3. Paste it into **Server → TorBox**, and save it.
4. In the same place, untick the trackers that [TorBox should not download from](#what-torbox-does-not-have-yet). By default it downloads from all of them.

The key is for the whole server, and every user uses it by default.

## What TorBox does not have yet

TorBox also downloads what you watch from a tracker. Once it is ready, the other episodes of the season pack start from there, and every other TorBox subscriber can reach it too, even without a tracker account. TorBox keeps it for [at least 30 days](https://support.torbox.app/en/articles/9961332-how-long-are-torbox-files-stored-for), and the more popular ones for longer. This has a price, so you can turn it off for each tracker on the **Server → TorBox** card:

- **TorBox downloads with your tracker account.** For this it gets the `.torrent` file, which contains the key of your account. Other subscribers cannot see it.
- **It always downloads the whole torrent,** even if you only watch one episode of a season. The tracker sees this as your download too, next to that of your server: it lowers your ratio, and you have to seed it. TorBox only seeds for as long as your plan allows, and the rest is up to your server. nCore and HunTorrent also count the time when only a part of the torrent is on it; for other trackers it is worth turning on **Always download the whole torrent**.
- **Not every tracker allows it.** According to [TorBox](https://support.torbox.app/en/articles/10031226-what-private-trackers-are-allowed), no private tracker officially supports it. Check the rules of your tracker, and turn it off where it is forbidden.

The server only hands a torrent over when you are really watching it; just looking into a video is not enough. Torrents of 500 files or more are not handed over, because TorBox may pack them into a single ZIP, and nothing can be played from that.

**If it fails:** TorBox sometimes downloads a torrent but cannot process it, and shows `failed` next to it in its list. The video still starts from the tracker then. The server does not try again by itself, because each try is another whole download for the tracker. If you want another try, delete the torrent from the list of TorBox: a day later, when you watch it again, the server hands it over again.

## Users without a tracker

On the **Users** page you can choose for everybody whether they may use TorBox. It works together with the [allowed trackers](../family/#allowed-trackers):

| Tracker | TorBox | What does the user get? |
| :--- | :--- | :--- |
| allowed | on | everything, and what TorBox has starts from there |
| allowed | off | everything, but always from the tracker |
| not allowed | on | only what TorBox has |
| not allowed | off | nothing |

**Example:** if you allow no tracker for a friend, only TorBox, your server still looks for the movie on the trackers, but only shows them the results that TorBox already has. Nothing they do can start a download or seeding.

## What to expect

- **They only have a part of the Hungarian content.** The rest starts from the tracker as before.
- The video goes through your server, so when you watch from outside, the upload speed of your home still matters.
