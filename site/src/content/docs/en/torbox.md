---
title: TorBox
description: Torrents that TorBox already has start from there at once.
---

[TorBox](https://torbox.app) is a subscription service that downloads torrents on its own servers. HunSource is complete without it; if you have a subscription, it is used like this:

| The torrent is… | Where does the video start from? |
| :--- | :--- |
| already on your server | your server, as before |
| on TorBox | TorBox: it takes no space, and does not have to be seeded |
| on neither | the tracker, as before |

What starts from TorBox is marked with **⚡ TorBox** in the stream list. When sorting by the number of seeders these come first, because they start at once; it can also be a criterion of its own on the [Stream list](../stream-list/) page. If TorBox gets stuck, the rest of the video comes from the torrent.

## Good to know

- TorBox only gets the identifier of the torrent, and nothing about your tracker account.
- What you watch from there also appears in the list of your TorBox account. You can delete it there at any time.
- The traffic of TorBox does not go through the [VPN](../https-vpn/), because it is not torrent traffic.

## Turning it on

1. Subscribe to TorBox. The free plan is not enough, because it has no API.
2. Copy your API key from the settings of TorBox.
3. Paste it into **Server → TorBox**, and save it.

The key is for the whole server, and every user uses it by default.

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
