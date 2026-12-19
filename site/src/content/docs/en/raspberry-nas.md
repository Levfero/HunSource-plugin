---
title: Raspberry Pi and NAS
description: What to look out for on a Raspberry Pi, Synology, QNAP or another NAS.
---

HunSource is made for these too: it does not convert video, so it needs little processor time and about 100–200 MB of memory.

## Raspberry Pi

The steps are the same as on [Linux](../install/). What to look out for:

- **You need a 64-bit system.** Either the 64-bit Raspberry Pi OS Lite or Ubuntu Server. `uname -m` has to say `aarch64`.
- **A Pi 4 or Pi 5** is recommended, with at least 2 GB of memory.
- **Use a network cable.** Wi-Fi is often too slow for 4K.
- **Do not keep the movies on the SD card.** Constant writing wears it out, and it is slow. Connect an SSD or a hard disk to a USB 3 port, and [set the folder](../install/#where-do-the-movies-go).

:::note
The ARM64 version is made with every release, but so far we have only tried it in an emulated environment, not on a real Raspberry Pi. If something is wrong, look at [troubleshooting](../troubleshooting/).
:::

## Synology

1. Open **Container Manager**, go to **Project**, and click **Create**.
2. Give it a name (`hunsource`), and choose a folder, for example `/docker/hunsource`.
3. As the source, choose to create a docker-compose.yml, and paste what is on the [installation page](../install/).
4. Start it, and open `http://address-of-the-NAS:7070`.

If you want the movies in a shared folder, the program needs the right to write there. Over SSH:

```sh
sudo chown -R 1000:1000 /volume1/docker/hunsource/data
```

## Other NAS

| System | Where to paste `compose.yaml` |
| :--- | :--- |
| QNAP | Container Station → Applications → Create |
| TrueNAS | Apps → Discover Apps → Install via YAML |
| Unraid | the Compose Manager plugin, Add New Stack |

We have not tried it on a NAS yet, and the names of the menus may differ between versions. What matters is the same everywhere: the contents of `compose.yaml`.

It does not run on an older NAS with a 32-bit ARM processor. If port 7070 is taken, see [troubleshooting](../troubleshooting/#the-port-is-taken).
