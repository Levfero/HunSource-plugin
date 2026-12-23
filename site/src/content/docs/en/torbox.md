---
title: TorBox
description: Playing from TorBox, uploading with a switch for each tracker, and what you risk with it.
---

[TorBox](https://torbox.app) is a subscription service that downloads torrents on its own servers. HunSource is complete without it; if you have a subscription, it is used like this:

| The torrent is… | Where does the video start from? |
| :--- | :--- |
| already on your server | your server, as before |
| on TorBox | TorBox: it takes no space, and does not have to be seeded |
| on neither | the tracker, as before, and meanwhile the server uploads it to TorBox too |

What starts from TorBox is marked with **⚡ TorBox** in the stream list. If TorBox gets stuck, the rest of the video comes from the torrent.

## Before you turn it on

:::caution[You may put your tracker account at risk]
To upload, the server hands the `.torrent` file to TorBox, **with the key of your tracker account in it**. From then on TorBox downloads and seeds in your name. Several private trackers forbid such services, and **may ban you for it**. Read the rules of your tracker, and if it is not allowed, or you are not sure, turn the upload off for it.
:::

- **The upload is on for every tracker by default,** as soon as you give a key. Without a key the server sends nothing to TorBox.
- The tracker may count the download of TorBox to your account too, next to that of your server.
- Playing does not involve the tracker: TorBox only gets the identifier of the torrent.
- The traffic of TorBox does not go through the [VPN](../https-vpn/), because it is not torrent traffic.

## Turning it on

1. Subscribe to TorBox. The free plan is not enough, because it has no API.
2. Copy your API key from the settings of TorBox.
3. Paste it into **Server → TorBox**, and save it.
4. In the list **From where should it upload to TorBox?**, untick the trackers that you want to leave out.

The key is for the whole server, and every user uses it.

## What to expect

- **They will only have a part of the Hungarian content.** The more people upload, the more there will be.
- Your plan limits how many torrents TorBox downloads at once. The rest waits in a queue there.
- Whether TorBox seeds the uploaded torrents, and for how long, depends on your settings there and on your plan.
- The video goes through your server, so when you watch from outside, the upload speed of your home still matters.
