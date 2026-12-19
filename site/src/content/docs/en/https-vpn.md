---
title: HTTPS and VPN
description: An encrypted address for the player, and a hidden IP address for the torrents.
---

## HTTPS

Some players only accept addresses that start with `https`. **Server → Encrypted connection (HTTPS)** has three ways:

| Way | When it is good |
| :--- | :--- |
| **Turn on for the home network** | you only watch at home. One click, no registration |
| **A name of your own, for free** | you want to reach it from outside too. With a DuckDNS or myaddr name; the server takes care of the certificate |
| **A certificate of your own** | you already have a name and a certificate |

The new address uses port 7443. After turning it on, open the web page at this address, and copy the address of the add-on from there.

Reaching it from outside your home has a page of its own: [Tailscale, a name of your own, Cloudflare](../remote/).

## VPN for the torrents

On the **VPN** page you can add the **WireGuard file** of your provider. Only the torrent traffic goes through it, not your player or the web page.

- If the VPN breaks, the torrents **stop**, and do not go on with your own address.
- You can add several servers: if one does not answer for a minute, the next one is used.
- **Check the VPN** shows which address the others see.
- Other downloaders cannot connect to you through it, so uploading may be slower.

:::caution
Look at the rules of your tracker: some want to know in advance if you use a VPN.
:::
