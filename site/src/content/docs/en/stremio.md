---
title: Stremio
description: What Stremio is, how to install it, and how to add HunSource to it.
---

[Stremio](https://www.stremio.com/) is a free media player for computers, phones and smart TVs. Like Nuvio, it works through **add-ons**, and HunSource is one of them.

Stremio is not our program, so always get it from its official site or from a store.

## How does it work?

Stremio comes with a built-in catalogue (**Cinemeta**), so movies and series appear right away (in English), but it has no sources of its own: HunSource provides those.

A handy feature is the **Stremio account**: once you sign in with a free account and add HunSource on a computer or a phone, the add-on automatically syncs to your TV and other devices.

## Installing it

| Device | Where from |
| :--- | :--- |
| Windows, macOS, Linux | from the [official download page](https://www.stremio.com/downloads) (Flatpak is available on Linux too) |
| Android phone and tablet | [Google Play](https://play.google.com/store/apps/details?id=com.stremio.one) or APK from the [official site](https://www.stremio.com/downloads) |
| Android TV, Google TV | [Google Play](https://play.google.com/store/apps/details?id=com.stremio.one) or Android TV APK from the [official site](https://www.stremio.com/downloads) |
| Samsung TV (2019 and newer) | Samsung Apps store |
| LG TV (2020 and newer) | LG Content Store |
| iPhone, iPad, browser | [Stremio Web](https://web.stremio.com/) in Safari or another browser (HunSource serves direct HTTP/HTTPS streams, so it plays without a separate local streaming server) |

## Adding HunSource

Open the web page of HunSource at the network address of the server (not `localhost` if you want to watch on other devices), and go to the **Player** page.

![The Stremio card and add-on address on the Player page](../../../images/en/player.webp)

### With one click

If Stremio is installed on the same device where you opened the HunSource web page:

1. On the **Player** page, click **Open in Stremio** on the **Stremio** card.
2. Stremio opens the details of HunSource: click **Install**.

### By hand, or from another device

1. On the **Player** page, copy the **Address of the add-on** (it ends in `manifest.json`).
2. In Stremio, open **Addons**.
3. Paste the address into the search field (or **Add Addon**), and press Enter.
4. In the window that opens, click **Install**.

:::tip
**On a TV** you do not have to type the address with the remote: sign in with the same Stremio account on a phone or a computer, add HunSource there, and it appears on the TV automatically.
:::

## Hungarian catalogue and descriptions

Stremio's built-in catalogue is in English. If you want Hungarian titles, descriptions and more rows, you can add [AIOMetadata](../catalogue/) next to HunSource in the same way.

## Other Stremio-compatible programs

Because HunSource provides a standard Stremio add-on address (`manifest.json`), it can also be added to other programs and aggregators that accept Stremio add-ons — for example behind **AIOStreams**. Templates saved from AIOStreams can also be loaded on the **Stream list** page of HunSource.

## If it does not work

- **It refuses the address (Stremio Web or a TV):** Stremio Web and several TV apps only accept `https` addresses. Turn on [HTTPS](../https-vpn/), and add the new address.
- **It works on this computer, but not on the TV:** check that you did not add a `localhost` address, and that the TV is on the same network. For watching away from home, see [remote access](../remote/).
- **No results for a movie:** see [troubleshooting](../troubleshooting/#no-results-for-a-movie).
