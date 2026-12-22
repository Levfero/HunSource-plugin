---
title: Hungarian subtitles
description: How HunSource matches, fixes and converts Hungarian subtitles, and when borrowing from another torrent helps.
---

HunSource serves not only the video file: it also detects separate Hungarian subtitle files (`.srt`, `.ass`, `.ssa`, `.vtt`) inside the torrent and offers them to your player automatically.

## How do subtitles work?

- **Matched to the episode:** inside a full-season pack, the server identifies which subtitle file belongs to the exact episode you started (by file name or season/episode numbering) and offers only that one.
- **Only from the watched torrent:** when your player requests subtitles separately, HunSource knows which torrent you are currently watching, avoiding out-of-sync subtitles from other releases.
- **Menu labels:** subtitles from the watched torrent appear as **Included** in your player's subtitle menu. Forced subtitles (translating only signs or foreign dialogue) are marked separately.

## Fixing character encoding

Many older Hungarian `.srt` files use legacy Windows encoding (`CP1250`) or UTF-16, causing accented letters (`ő`, `ű`) to show up garbled on TVs and phones.

HunSource automatically detects and converts them to **UTF-8** on the fly, so accents display properly on every player without any configuration.

## Styled (ASS) subtitles

Common in anime, `.ass` and `.ssa` subtitles include colours, fonts and positioned signs, but not every player supports them.

- HunSource offers them in **two forms**: the original styled `.ass`, and a version converted on the fly to **WebVTT** *(converted)*.
- **In Nuvio**, the styled version comes first unless the file is larger than 16 MB (huge files with animated signs can slow down phones and TVs — for those, the lightweight WebVTT comes first automatically).
- In the converted version **the lyrics of songs are ordinary lines too**, even if the original animates them syllable by syllable.
- Conversion yields regularly so it never interrupts other viewers on the server.

## Borrowing subtitles from another torrent

If a release has no separate Hungarian subtitle file of its own, HunSource can offer the Hungarian subtitle from **another torrent** of the same movie or episode (labelled **From another source – nCore**).

![Borrowing subtitles setting on the Stream list page](../../../images/en/subtitles.webp)

- **Where to set it:** **Stream list → Subtitles → Hungarian subtitles from another torrent if the watched one has none**. Off by default.
- **Things to keep in mind:**
  - The other torrent's subtitle file is only downloaded when the player asks for it: when you pick it, or when the player picks a subtitle by itself.
  - Nuvio on TVs (webOS, Tizen) collects the subtitles of **every** source in the list if the watched one has none. With borrowing turned off, HunSource refuses these, so other torrents never start by themselves.
  - Because it was made for a different release, it may be **out of sync** (adjustable with your player's subtitle delay).
  - That other torrent also has to be seeded afterwards — which is why HunSource never borrows from trackers that require downloading the entire torrent (so a 100 KB subtitle never triggers a 20 GB download).
