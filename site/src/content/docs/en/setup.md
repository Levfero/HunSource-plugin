---
title: First steps
description: Tracker account, TMDb key and the player, in five minutes.
---

Everything happens on the web page of HunSource, for example `http://192.168.1.10:7070`. Always open it at the network address of the server, not as `localhost`, because your player gets this same address.

The page starts in Hungarian. You can switch to English on the login page, or at the bottom left.

## 1. Tracker accounts

On the **Trackers** page choose the tracker from the list of the **New tracker** card, then enter your name and password. The server logs in at once, and only saves them if that worked. Your passwords stay on your own server.

Below it are only the trackers that you have already set up. You can change or remove the account there.

![The Trackers page](../../../images/en/trackers.webp)

**If the tracker refuses even the right password:** the login of some sites has a check that a program cannot pass; IPTorrents may be one of them. Tick **Also give the cookie of my browser, as a fallback**, and copy the cookie of your browser there; the page explains how, step by step. HunSource tries the password first, and only logs in with the cookie if the tracker has refused that. When the cookie expires, HunSource tells you, and you have to enter a new one.

**HunTorrent:** it is only possible to log in with a cookie, so no password is asked for.

## 2. TMDb key

Optional, but recommended: it finds more Hungarian series, and the [age limit](../family/) needs it. It is free.

1. Register at [themoviedb.org](https://www.themoviedb.org/).
2. In the settings of your account, ask for a key under **API**.
3. Paste it under **Server → TMDb**.

HunSource uses the TMDb API, but is not endorsed or certified by TMDb.

## 3. The player

On the **Player** page copy the **Address of the add-on**, and paste it into your player:

- **Nuvio:** Settings → Content & Discovery → Addons. In detail, with the installation: [Nuvio](../nuvio/).
- **Stremio:** on the same device with the **Open in Stremio** button, elsewhere by pasting it into the search field of the add-ons. In detail: [Stremio](../stremio/).
- **Kodi and Prowlarr / Sonarr / Radarr:** see the **Integrations** section ([Kodi](../kodi/), [Prowlarr, Sonarr, Radarr](../torznab/)).

![The Player page](../../../images/en/player.webp)

:::caution
This address contains your key. Treat it like a password. If somebody else got hold of it, ask for a new one at the bottom of the **Player** page.
:::

If your player only accepts `https` addresses, turn on [HTTPS](../https-vpn/).

## 4. Catalogue

HunSource only gives the source. To see movies on the home screen of Nuvio, with posters and descriptions, you also need an [add-on for catalogues and metadata](../catalogue/). We recommend AIOMetadata.

## 5. Try it

Open a movie in the player. The results appear in 1–2 seconds, the one with the most seeders first. Choose one, and it starts in a few seconds.

No results? See [troubleshooting](../troubleshooting/).
