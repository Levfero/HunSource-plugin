---
title: Kodi
description: What Kodi is, how to install the StremHU add-on, and how to pair it with HunSource.
---

[Kodi](https://kodi.tv/) is a free, open-source media player and media centre for TVs, computers, phones and Raspberry Pis. HunSource works with it through the **StremHU Kodi add-on** (`plugin.video.stremhu`).

Neither Kodi nor the StremHU Kodi add-on is our program, so always install them from their official sources.

## How does it work?

HunSource supports the same Kodi interface and device pairing as StremHU Source. The StremHU Kodi add-on asks HunSource for streams by IMDb identifier, using your user preferences (order, filters, age limit), and plays the video directly from your server.

To browse movies and series in Kodi, you typically also need a metadata/catalogue add-on (such as **TMDb Helper**) that uses StremHU as a player.

## Installing Kodi

| Device | Where from |
| :--- | :--- |
| Android phone, tablet, Android TV, Google TV | [Google Play](https://play.google.com/store/apps/details?id=org.xbmc.kodi) or APK from the [official site](https://kodi.tv/download/) |
| Windows | Microsoft Store or installer from the [official site](https://kodi.tv/download/) |
| macOS | `.dmg` package from the [official site](https://kodi.tv/download/) |
| Linux | [Flathub](https://flathub.org/apps/tv.kodi.Kodi) (Flatpak) or your distribution's package manager |
| Raspberry Pi, media boxes | with LibreELEC or CoreELEC |
| iPhone, iPad | `.ipa` sideloading from the [official site](https://kodi.tv/download/) |

## Installing the StremHU add-on

1. In Kodi, allow unknown sources: **Settings → System → Add-ons → Unknown sources**.
2. Add a file source: **Settings → File manager → Add source**.
3. Enter `https://s4pp1.github.io/repository.stremhu/` as the path, and give it a name (for example `StremHU`).
4. Go to **Add-ons → Install from zip file**, open the source you added, and install `repository.stremhu`.
5. Then choose **Install from repository → StremHU Repository → Video add-ons → StremHU**.

## Pairing with HunSource

On a TV you do not have to type your API key: a four-digit code links Kodi to your HunSource account.

![The Pair a device page with the server address and code field](../../../images/en/device.webp)

1. Open the web page of HunSource at the network address of the server, and go to **Pair a device**.
2. Copy the **Address of the server** (for example `http://192.168.1.10:7070`), and enter it in the settings of the StremHU Kodi add-on.
3. Kodi shows a **four-digit code** (and mentions `/activate`, which opens this same page).
4. On the **Pair a device** page of HunSource, enter the code under **Code**, and click **Pair**.

Kodi then uses the server in the name of the logged-in user, with their **Stream list** preferences and any [age limit](../family/).

## If it does not work

- **Kodi cannot reach the server:** make sure you used the network address of the server instead of `localhost`, and that both devices are on the same network. For watching away from home, see [remote access](../remote/).
- **The code expired:** pairing codes are only valid for a short time. Ask for a new one in the add-on and enter it right away.
- **No results for a movie:** see [troubleshooting](../troubleshooting/#no-results-for-a-movie).
