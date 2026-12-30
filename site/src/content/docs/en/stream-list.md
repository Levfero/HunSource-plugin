---
title: Search, stream list and templates
description: How HunSource searches several trackers at once, and how to set up sorting, filters, card templates and the storage card.
---

On the **Stream list** page, every user can tailor which results appear and how they look according to their own preferences and devices (TV, phone, connection speed).

## How does HunSource search?

When you open a movie, series or anime in your player:

1. HunSource resolves the title (it understands **IMDb**, **TMDb**, **TVDB**, **Kitsu** and **MyAnimeList** identifiers, including absolute episode numbering for anime).
2. It **searches all configured trackers at once** (limited to those allowed for the user). If one tracker is slow or down, you still get the results from the others.
3. If the identifier returns nothing, it automatically falls back to **searching by title** (accepting only torrents whose name is really about that title: asking for *Dexter* does not give you episodes of *Dexter: Original Sin*, and asking for *It* does not give you *It Comes at Night*).
4. Identical torrents found on multiple trackers are **merged into a single result** with combined seeder counts.
5. On nCore, it reads the exact audio and subtitle languages from the torrent's **details page** and saves them permanently for future searches.

With diagrams, catalogue by catalogue: [How does it work?](../how-it-works/)

## Order and filters

What is already downloaded (`⚡`) always appears first, followed by what you watched last (`🕒`) and partially downloaded files (`⬇️`). The rest is ordered from top to bottom by **Stream list → Order** — drag items or use the arrows to rearrange them.

![Order, filters and live card preview on the Stream list page](../../../images/en/list.webp)

### Common setup examples

- **“Always start as fast as possible” (default):** `Number of seeders` first. Because two torrents rarely have the exact same number of seeders, the best-seeded one usually wins. If you use [TorBox](../torbox/), the torrents that they have come first, because those start at once.
- **“What TorBox has first, and Hungarian within that”:** put `TorBox has it` first, then `Language of the sound`.
- **“Hungarian audio first, best picture within that”:** put `Language of the sound` first (with `Hungarian` at the top), then `Resolution`, then `Number of seeders`. A Hungarian 1080p release will rank above an English 4K release.
- **“The list is too long on a TV”:** under **Resolution**, enable **Only the best of each resolution** with `2` or `3` — keeping only the top 2–3 results for 4K, 1080p, and so on.

### What is worth hiding?

Under **Hide these**, you can filter out formats you do not want or your TV cannot play:

| Filter | When to turn it on |
| :--- | :--- |
| **HDR and Dolby Vision** | On older TVs/monitors where HDR looks washed out or purple. |
| **3D** | On ordinary screens where 3D movies appear doubled or squeezed. |
| **Source: CAM, Remux** | To skip cinema recordings (`CAM`) or huge uncompressed disc copies (`Remux`, 50–80 GB). |
| **Encoding: AV1, x265** | On older TVs or low-power boxes if playback stutters or shows a black screen with sound. |
| **Files larger than this (GiB)** | On slower connections or smaller disks (e.g. hide anything over `15` GiB). |
| **Fewer seeders than this** | To only see reliably fast torrents (e.g. at least `3` seeders). What TorBox has is not hidden. |

## Card templates and AIOStreams

Under **Stream list → Look of the results**, you can pick from four built-in cards (**Standard**, **Short**, **Classic**, **Cinema**) with a live preview. The **Standard** card shows colour-coded resolution markers (`🟣 4K`, `🔵 Full HD`, `🟢 HD`, `🟡 SD`), a highlighted “Used last time” line, a header divider, and detailed release info.

Choosing **Custom** lets you write your own template using the **AIOStreams** template language — `.json` template files exported from AIOStreams can also be imported directly with **Load from a file**.

**Example template snippets:**
- `{stream.resolution}` → `2160p`
- `{? · {stream.encode}?}` → prints the dot and codec only if known (e.g. ` · x265`)
- `{service.cached["⚡ {text.downloaded}"||"{?⬇️ {stream.downloadProgress}?}"]}` → `⚡ Downloaded` when complete, `⬇️ 42%` when partially downloaded, and empty when not started.

Click any entry under **Fields to insert** to insert it at the cursor. Invalid templates cannot be saved, so you cannot break the stream list.

## Searching by name from the player

If you are looking for a title, local show or pack that catalogues (Cinemeta / AIOMetadata) do not know, type its name into your player's search bar: HunSource searches your trackers directly and shows the matches in a **HunSource** row (with selectable episodes for season packs).

- **Setting:** **Stream list → Search from the player**.
- When you open a torrent picked by name, your stream-list filters do not hide it.
- Disabled for accounts with an age limit.

## Storage and tracker status in the stream list

By default, a **💾 HunSource** summary card appears at the bottom of the results:

- **A bar and a percentage** (`▓▓▓░░░░░░░ 32%`), and below it the used, total and free space.
- **With a storage limit** it is about the user's own limit.
- **Without a user limit** it is about the global storage limit of the server. If there is none either, it is about the disk: the downloaded torrents and the free space together are 100%.
- **Below it, tracker status:** `🟢` for working trackers, `🔴` for trackers that reported a problem (only configured trackers allowed for that user are shown).

If you prefer not to see this card, turn off **Show storage in the stream list** under **Stream list → Downloaded content**.

![Subtitles, search from the player, Downloaded content and storage toggle on the Stream list page](../../../images/en/subtitles.webp)

## Setting the language

Under **Stream list → Language**, choose whether texts shown by HunSource inside your player (such as *Downloaded*, *Hungarian subtitles*, or warnings) appear in Hungarian or English. This is independent of the audio language order.
