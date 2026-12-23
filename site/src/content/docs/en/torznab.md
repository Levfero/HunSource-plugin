---
title: Prowlarr, Sonarr, Radarr
description: How to use HunSource as a Torznab indexer in Prowlarr, Sonarr and Radarr.
---

**Radarr** (for movies) and **Sonarr** (for series) automatically track and fetch the titles you choose, and **Prowlarr** manages your indexers in one place and syncs them to both. HunSource can be added to them as a standard **Torznab indexer**.

These are not our programs, so always install them from their official sites or official Docker images.

## How does it work?

Unlike Nuvio, Stremio and Kodi, here **HunSource does not download or play the video itself**. HunSource only **searches** all of your configured trackers and hands over the `.torrent` file.

Downloading and seeding happen in your own torrent client (for example qBittorrent, Transmission or Deluge), under your tracker account. The benefit is that you only have to set up your tracker accounts (and things like two-factor login or cookies) once in HunSource, and the other programs can search them through it.

## Installing them

All three programs can run on the same server (NAS, Raspberry Pi, Linux, Windows or macOS), usually in Docker alongside a torrent client:

| Program | What it is for | Official site |
| :--- | :--- | :--- |
| **Prowlarr** | managing indexers in one place | [prowlarr.com](https://prowlarr.com/) |
| **Sonarr** | tracking and downloading series | [sonarr.tv](https://sonarr.tv/) |
| **Radarr** | tracking and downloading movies | [radarr.video](https://radarr.video/) |

## Adding HunSource

Open the **Player** page of HunSource and look for the **Prowlarr, Sonarr, Radarr** card. You need two values from there:

- **Torznab address:** for example `http://192.168.1.10:7070/api/torznab`
- **API key:** the key of your user

![The Prowlarr, Sonarr, Radarr card on the Player page](../../../images/en/torznab.webp)

### Prowlarr

If you use both Sonarr and Radarr, the easiest way is to add HunSource once in Prowlarr:

1. Open **Indexers → Add Indexer**.
2. Choose **Generic Torznab**.
3. Paste the **Torznab address** into **URL**, and the **API key** into **API Key**.
4. Click **Test**, then **Save**.

### Directly in Sonarr and Radarr

You can also add it directly without Prowlarr:

1. Open **Settings → Indexers → +**.
2. Under **Torrents**, choose **Torznab → Custom**.
3. Enter the **Torznab address** and the **API key**.
4. Check the categories (`2000` – Movies in Radarr, `5000` – TV in Sonarr), then click **Test** and **Save**.

## Things to keep in mind

- **Not available with an age limit:** use the key of a user who has no [age limit](../family/), because Torznab searches cannot be rated reliably.
- **Searching by ID and by name:** HunSource supports `search`, `tvsearch` and `movie` queries (with `q`, `imdbid`, `tmdbid`, `tvdbid`, `season` and `ep`). If no tracker has anything under the identifier, it also searches by title, for at most 20 seconds. What a tracker lists under the IMDb identifier of another movie or series is left out.
- **Empty RSS feed:** requests for the newest uploads without a query or identifier return an empty list, because the trackers have no such feed here. Automatic and interactive searches by title or identifier work as usual.
- **On the same machine (in Docker):** if Prowlarr, Sonarr or Radarr also run in Docker, `localhost` does not point to HunSource: use the network IP address of the server, or put them on a shared Docker network.

## If it does not work

- **Incorrect credentials (`100`):** check the **API key**. If you requested a new address on the **Player** page, the key changed too and has to be updated in the program.
- **Not available with an age limit (`102`):** use the key of a user without an age limit.
- **The test cannot reach the server:** make sure Prowlarr, Sonarr or Radarr can reach the IP address and port you entered (`7070`, or `7443` for HTTPS).
- **No results:** check on the **Trackers** page of HunSource that at least one working tracker account is set up.
