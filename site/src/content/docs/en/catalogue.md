---
title: Catalogue (AIOMetadata)
description: Where the rows of the home screen, the posters and the descriptions come from.
---

HunSource only gives the **source**: where a movie can be played from. Two more things are needed to browse in your player:

- **Catalogue:** the rows of the home screen, the categories of **Discover**, and the search.
- **Metadata:** the posters, the descriptions, the cast, the seasons and episodes.

If you use **Nuvio**, the home screen stays empty without these, so you do need an add-on for them. Stremio has a built-in catalogue, but only in English.

[AIOMetadata](https://aiometadatafortheweebs.midnightignite.me/configure/) gives both, is free, can be customised, and has descriptions in many languages. This is what we recommend.

:::note
AIOMetadata is not our service, it is run by volunteers. It has no access to your trackers or to HunSource.
:::

## With a ready-made setup

We have a setup you can start from: 187 catalogues of movies, series and anime, by streaming service too, in Hungarian. You can change the language afterwards.

1. Download [aiometadata-config-levfero.json](../../aiometadata-config-levfero.json). (Right click, save as.)
2. Open the [Configuration page of AIOMetadata](https://aiometadatafortheweebs.midnightignite.me/configure/#configuration).
3. Load the file with the **Import Configuration** button. You should see *Imported 187 enabled catalogs*.
4. Choose your language under **General → Display Language**.
5. Enter your **MDBList** key in the **Integrations** menu: most of the lists come from there, and it cannot be saved without one. You can get it for free with the **Get Key** link.
6. Click **Save Configuration**, and choose a password. You need it to change anything later, so write it down.
7. Add the **Install URL** that you get to your player, just like the address of HunSource. For Nuvio it is [described step by step](../nuvio/#adding-the-add-ons).

For Nuvio we also recommend our [Hungarian collections](../nuvio/#hungarian-collections), which arrange the catalogues into folders.

## On your own

On the **Presets** page you can choose what you watch, and how many rows you want. After that:

- **General → Display Language:** the language of titles and descriptions.
- **Catalogs:** which rows are shown, and in which order.

We also have a smaller setup of 37 catalogues, which needs no MDBList key and can be loaded next to your own settings: download [aiometadata-setup-levfero.json](../../aiometadata-setup-levfero.json), and load it under **Import a setup** at the bottom of the **Presets** page. The [Hungarian collections](../nuvio/#hungarian-collections) do not work with this one.

## For children

**Filters → Content Rating** hides titles above an age from the catalogue as well. Together with the [age limit](../family/) of HunSource, children neither see nor can play them.
