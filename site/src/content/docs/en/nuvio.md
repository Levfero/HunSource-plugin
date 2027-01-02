---
title: Nuvio
description: What Nuvio is, how to install it, and how to add HunSource to it.
---

[Nuvio](https://nuvio.tv/) is a free, open-source media player for phones, TVs and computers. It is empty on its own: you choose which **add-ons** it works from. HunSource is one of these add-ons.

Nuvio is not our program, so always get it from its official site or from a store.

## What does a movie need?

Nuvio puts three things together, and HunSource only gives one of them:

| What is it? | What do you see of it? | Where does it come from? |
| :--- | :--- | :--- |
| **Catalogue** | the rows of the home screen, the categories of Discover, the results of a search | AIOMetadata |
| **Metadata** | poster, description, cast, seasons and episodes | AIOMetadata |
| **Source** | the list of what can be played, and the movie itself | **HunSource** |

Without a catalogue and metadata there is nothing to click on, and without a source there is nothing to play. So **add both** to Nuvio: [AIOMetadata](../catalogue/) and HunSource.

## Installing it

| Device | Where from |
| :--- | :--- |
| Android phone and tablet | [Google Play](https://play.google.com/store/apps/details?id=com.nuvio.app) or [APK](https://github.com/NuvioMedia/NuvioMobile/releases/latest) |
| Android TV, Google TV | [Google Play](https://play.google.com/store/apps/details?id=com.nuvio.app) or [APK](https://github.com/NuvioMedia/NuvioTV/releases/latest) |
| iPhone, iPad | AltStore or SideStore, following the [official steps](https://github.com/NuvioMedia/NuvioMobile#get-nuvio-mobile) |
| Samsung and LG TV | with the [Nuvio TV Installer](https://github.com/NuvioMedia/NuvioTVSmart#get-nuvio-tv), from a computer or a phone |
| Windows, macOS, Linux | [beta version](https://github.com/NuvioMedia/NuvioDesktop/releases/latest) |
| Browser | [web.nuvio.tv](https://web.nuvio.tv/), a preview; [it needs a permission](#nuvio-in-the-browser) |

## Adding the add-ons

Have both addresses ready first:

- **AIOMetadata:** the **Install URL**, as described on the [page about the catalogue](../catalogue/).
- **HunSource:** the **Address of the add-on** on the **Player** page.

![The add-on address on the Player page](../../../images/en/player.webp)

Both end in `manifest.json`. Then, in Nuvio:

1. Open **Settings → Content & Discovery → Addons**.
2. Paste the address of AIOMetadata into **Addon URL**, and install it.
3. Do the same with the address of HunSource.
4. Go back to the home screen: the rows appear. Open a movie, and the results of HunSource are among the sources.

**On a TV** you do not have to type with the remote: on the Addons page choose to manage them from your phone, scan the QR code, and paste the addresses on the phone.

:::tip
If the menus of your Nuvio are different, update it, or look for **Addons**. **Plugins** are something else, do not enter this address there.
:::

## Nuvio in the browser

At [web.nuvio.tv](https://web.nuvio.tv/) you can use Nuvio without installing anything. You add the add-ons the same way, but if you reach HunSource on your home network or through Tailscale, it needs two things:

- **An `https` address.** The website of Nuvio accepts nothing else. [How to turn it on.](../https-vpn/)
- **A permission in your browser.** Chrome and Edge do not let a website simply reach your home network. Here they do not even ask, and Nuvio only says: **Unable to load manifest**.

Give the permission once in every browser:

1. On the page of Nuvio, click the icon before the address in the address bar, and open **Site settings** (in Edge, the permissions of the site).
2. At **Local network**, choose **Allow**.
3. Reload the page of Nuvio.

## Hungarian collections

On the home screen of Nuvio you can also arrange the catalogues into folders, these are the **collections**. We have a ready-made set: 10 streaming services and 22 genres. Its titles and pictures are in Hungarian.

It only works together with our [ready-made AIOMetadata setup](../catalogue/#with-a-ready-made-setup), because it uses the catalogues of that one. So add that first.

1. Download <a href="../../nuvio-collections-levfero.json" download>nuvio-collections-levfero.json</a>. It is also on the interface, in the **Player** menu.
2. Open [**Collections** on the website of Nuvio](https://nuvio.tv/account/collections), and sign in with the account that you use in Nuvio.
3. Choose the downloaded file with the **Import** button.
4. Leave **Add as new** selected, and press **Add collections**. Your other collections stay.

:::caution
If you have already loaded an earlier version of ours, delete those two collections first, or you will have them twice. **Overwrite** replaces all of your collections, including your own.
:::

**On Android TV it works without an account too:** open **Settings → Content & Discovery → Collections** in Nuvio, choose **Import**, then **From URL**, and enter this address: `https://levfero.github.io/HunSource-plugin/nuvio-collections-levfero.json`

## Profiles

Nuvio can have several profiles, each with add-ons of its own. For a child, add a [separate user with an age limit](../family/) in HunSource, and use that address in their profile. For this, **Use primary profile's addons** has to be off in that profile.

## If it does not work

- **“Insecure HTTP connection”:** turn on [HTTPS](../https-vpn/), and add the new address.
- **It cannot reach the address:** is the phone or the TV on the same home network? If not, read about [remote access](../remote/).
- **The home screen is empty:** the [catalogue](../catalogue/) is missing.
- **A folder of a collection is empty:** the [ready-made AIOMetadata setup](../catalogue/#with-a-ready-made-setup) is missing, or other catalogues are turned on in it.
- **There is a page for the movie, but no source:** see [troubleshooting](../troubleshooting/#no-results-for-a-movie).
