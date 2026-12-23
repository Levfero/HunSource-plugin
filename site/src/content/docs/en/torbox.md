---
title: TorBox
description: Playing from TorBox, and uploading with a switch for each tracker.
---

[TorBox](https://torbox.app) is a subscription service that downloads torrents on its own servers. HunSource is complete without it; if you have a subscription, it is used like this:

| The torrent is… | Where does the video start from? |
| :--- | :--- |
| already on your server | your server, as before |
| on TorBox | TorBox: it takes no space, and does not have to be seeded |
| on neither | the tracker, as before, and if you have turned it on, the server uploads it to TorBox meanwhile |

What starts from TorBox is marked with **⚡ TorBox** in the stream list. When sorting by the number of seeders these come first, because they start at once; it can also be a criterion of its own on the [Stream list](../stream-list/) page. If TorBox gets stuck, the rest of the video comes from the torrent.

## Good to know

- **The upload is off by default,** and can be turned on for each tracker. It is worth finding out whether the tracker allows it.
- To upload, the server hands over the `.torrent` file, which has the key of your tracker account in it. The tracker may count the download of TorBox to your account too.
- Playing does not involve the tracker: TorBox only gets the identifier of the torrent.
- The traffic of TorBox does not go through the [VPN](../https-vpn/), because it is not torrent traffic.

## Turning it on

1. Subscribe to TorBox. The free plan is not enough, because it has no API.
2. Copy your API key from the settings of TorBox.
3. Paste it into **Server → TorBox**, and save it.
4. In the list **From where should it upload to TorBox?**, tick the trackers from which it should upload. This is optional, playing works without it.

The key is for the whole server, and every user uses it.

## What to expect

- **They will only have a part of the Hungarian content.** The more people upload, the more there will be.
- Your plan limits how many torrents TorBox downloads at once. The rest waits in a queue there.
- Whether TorBox seeds the uploaded torrents, and for how long, depends on your settings there and on your plan.
- The video goes through your server, so when you watch from outside, the upload speed of your home still matters.
