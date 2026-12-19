---
title: HTTPS, VPN, remote access
description: An encrypted address for the player, a hidden IP address for the torrents, and access from outside.
---

## HTTPS

Some players only accept addresses that start with `https`. **Server → Encrypted connection (HTTPS)** has three ways:

| Way | When it is good |
| :--- | :--- |
| **Turn on for the home network** | you only watch at home. One click, no registration |
| **A name of your own, for free** | you want to reach it from outside too. With a DuckDNS or myaddr name; the server takes care of the certificate |
| **A certificate of your own** | you already have a name and a certificate |

The new address uses port 7443. After turning it on, open the web page at this address, and copy the address of the add-on from there.

## From outside your home

The safest way is a private network, such as [Tailscale](https://tailscale.com/) or WireGuard: your phone reaches the server as if you were at home, and nothing has to be opened on your router.

The other way is a name of your own with HTTPS: for this, forward **TCP port 7443** to the server on your router. Never open 7070, because it is not encrypted.

If you use a reverse proxy (Caddy, Nginx, Traefik), set the outside address in `compose.yaml`:

```yaml
    environment:
      HUNSOURCE_PUBLIC_URL: https://movies.example.com
```

## VPN for the torrents

On the **VPN** page you can add the **WireGuard file** of your provider. Only the torrent traffic goes through it, not your player or the web page.

- If the VPN breaks, the torrents **stop**, and do not go on with your own address.
- You can add several servers: if one does not answer for a minute, the next one is used.
- **Check the VPN** shows which address the others see.
- Other downloaders cannot connect to you through it, so uploading may be slower.

:::caution
Look at the rules of your tracker: some want to know in advance if you use a VPN.
:::
