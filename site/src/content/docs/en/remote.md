---
title: Access from outside your home
description: Tailscale step by step, Cloudflare Tunnel and a name of your own, and what each is good for.
---

By default, HunSource can only be reached on your home network. To watch while travelling or somewhere else, you can choose from three ways:

| | Tailscale | A name of your own, with an open port | Cloudflare Tunnel |
| :--- | :--- | :--- | :--- |
| **Who is it for?** | you and your family | if you also need a device that cannot run Tailscale | if your provider gives no reachable IP address, and you have a domain |
| **Price** | free | free | the yearly price of the domain |
| **Open a port on the router** | no | 7443 | no |
| **Who can reach it?** | only your own devices | anybody who knows the address | anybody who knows the address |
| **App needed on the playing device?** | yes | no | no |

**If you are not sure, choose Tailscale:** it is the simplest, and your server is not exposed to the internet.

## Tailscale

[Tailscale](https://tailscale.com/) connects your devices into a private network of their own, wherever they are. Your phone reaches the server on mobile data as if it were at home. The connection is encrypted, nothing has to be set on your router, and it is free for personal use.

:::note
This is not the same as the **VPN** page of HunSource. That one hides your IP address from the torrents, while Tailscale lets you in to your own server. Both can be used at the same time.
:::

### 1. On the server

```sh
curl -fsSL https://tailscale.com/install.sh | sh
sudo tailscale up
```

The second command prints a link. Open it on any computer, and log in (for example with a Google account). This becomes your Tailscale account.

On Synology it is in the Package Center, for Windows on the [download page](https://tailscale.com/download).

### 2. On your phone

Install the Tailscale app from the store, log in with **the same account**, and turn it on. There are apps for Android TV, Apple TV and Fire TV too.

### 3. Try it

Ask for the Tailscale address of the server, on the server:

```sh
tailscale ip -4
```

You get an address that starts with `100.`. On your phone **turn off Wi-Fi**, and open `http://100.x.y.z:7070` in the browser. If HunSource appears, it works.

If you only use it on this one device, you are done: open the web page at this address, and copy the address of the add-on from there.

### 4. One address at home and away

The `100.` address can only be reached by devices that run Tailscale. The TV in the living room often does not, or cannot. It is better to make **the home address** reachable through Tailscale. Then the same add-on works everywhere, and you do not have to add it twice.

In the example the home address of the server is `192.168.1.10`; change it to yours:

```sh
echo 'net.ipv4.ip_forward = 1' | sudo tee /etc/sysctl.d/99-tailscale.conf
sudo sysctl -p /etc/sysctl.d/99-tailscale.conf
sudo tailscale set --advertise-routes=192.168.1.10/32
```

Then allow it:

1. Open **Machines** in the [admin console of Tailscale](https://login.tailscale.com/admin/machines).
2. Choose the server. Under **Subnets**, click **Review**.
3. Tick the address, and save.

From now on your phone reaches `http://192.168.1.10:7070` on mobile data too, if Tailscale is on. Fix the address of the server in your router, so that it does not change. The [HTTPS address for the home network](../https-vpn/) works the same way.

### 5. So that it does not expire

By default, Tailscale asks you to log in again every 180 days. It is worth turning this off for the server, otherwise one day it becomes unreachable: on the **Machines** page, choose **Disable key expiry** in the menu at the end of its row.

### Sharing it with somebody

On the **Machines** page, **Share** in the menu of the server makes an invitation. They accept it with their own Tailscale account, and only see this one machine. Give them the `100.` address, and add a [separate user](../family/) in HunSource.

### If it is slow

`tailscale status` shows how your device is connected. `direct` means directly, `relay` means through a relay, which is slower. Try another network then. The limit is usually the **upload** speed of your home: 1080p needs about 10–20 Mbit/s.

## A name of your own, with an open port

HunSource can get a free name and a certificate by itself, in the [HTTPS settings](../https-vpn/). For this, forward **TCP port 7443** to the server on your router. Do not open 7070, because it is not encrypted.

It does not work if your provider gives you a shared IP address (CGNAT). You can tell from the outside address of your router: it is different from what a “what is my IP” site shows. Ask them for an address of your own then, or choose Tailscale.

## Cloudflare Tunnel

**Tunnel** is part of Cloudflare Zero Trust: a small program on your server, `cloudflared`, connects out to Cloudflare, and the requests to your domain arrive through it. No port has to be opened, and your address is not visible.

:::caution[Read this first]
According to the [terms](https://www.cloudflare.com/service-specific-terms-application-services/) of Cloudflare, **video may only be served through their network with their paid services**. If you watch movies through it without those, they may limit your access. For watching movies we recommend Tailscale instead.
:::

What you need: a Cloudflare account, and a domain managed by Cloudflare (you can buy one there too).

1. **Set up HunSource from home first**, with a strong password for the administrator. After this, anybody can open the login page.
2. In the [Cloudflare dashboard](https://dash.cloudflare.com/) open **Networking → Tunnels → Create a tunnel**. Give it a name.
3. Copy only the **token** from the installation command: the long text at its end. Treat it like a password.
4. In `compose.yaml`, set the future address under `hunsource`, and add `cloudflared` next to it:

   ```yaml
   services:
     hunsource:
       # the other lines stay
       environment:
         TZ: Europe/Budapest
         HUNSOURCE_PUBLIC_URL: https://movies.yourdomain.com

     cloudflared:
       image: cloudflare/cloudflared:latest
       restart: unless-stopped
       command: tunnel run
       environment:
         TUNNEL_TOKEN: the-token
   ```

5. Start it again: `docker compose up -d`. In a few seconds the state of the tunnel becomes **Healthy** at Cloudflare.
6. On the **Routes** tab of the tunnel: **Add route → Published application**. Enter the subdomain (`movies`) and your domain, and as the **Service URL**: `http://hunsource:7070`
7. Open `https://movies.yourdomain.com`, and add the add-on again from the **Player** page.

What to look out for:

- Because of `HUNSOURCE_PUBLIC_URL`, **every** player gets this address, those at home too. By default, movies go through the internet (Cloudflare) even at home — you can avoid this with [Split-DNS](#split-dns-direct-at-home-tunnelled-away) below.
- Do not put the login page of Cloudflare Access in front of the whole address: players cannot log in there. If you protect the web page with it, leave the `/api` path open — or better yet, keep the admin interface off the internet altogether with the `Path` filter below.

### Turning off caching (Bypass cache)

If you serve playback through Cloudflare Tunnel, turn off Cloudflare caching for this subdomain:

1. In the Cloudflare dashboard, select your domain and open **Caching → Cache Rules → Create rule**.
2. Set the match condition to **Hostname** `equals` `movies.yourdomain.com`.
3. Under **Cache eligibility**, choose **Bypass cache** and click **Deploy**.
4. Under **Speed → Optimization**, keep **Rocket Loader** turned off so responses are not modified.

This stops Cloudflare's edge servers from trying to cache video, subtitle, or stream-list responses and avoids issues with HTTP `Range` requests.

:::note
**Bypass cache** reduces technical issues, but **does not by itself guarantee** compliance with Cloudflare's terms: proxying large video streams through Cloudflare's network is still covered by their service terms even when caching is bypassed. For this reason, pair it with [Split-DNS](#split-dns-direct-at-home-tunnelled-away) at home (so heavy home playback never goes through Cloudflare) or use Tailscale when away.
:::

### Exposing only player endpoints (strict Path filter)

If you leave the **Path** field empty on the tunnel route, the admin login page is exposed to the internet too. You can block it cleanly by entering this Go-compatible regular expression on a single line in the **Path** field under **Routes → Published application**:

```txt
^/(logo\.png|api/[^/]+/(stremio(-[A-Za-z0-9_-]+)?/(manifest\.json|(catalog|meta|stream|subtitles)/[^/]+/[^/]+(/[^/]+)?\.json)|stream/[^/]+|subtitles/[^/]+(/[^/]+)?))$
```

| What is allowed | Why it is needed |
| :--- | :--- |
| `/logo.png` | The add-on icon shown in players |
| `/api/<key>/stremio.../manifest.json` | The Stremio / Nuvio add-on manifest |
| `/api/<key>/stremio.../(catalog\|meta\|stream\|subtitles)/...json` | Catalogues, search, stream lists, and subtitle lists |
| `/api/<key>/stream/<token>` | Video stream playback |
| `/api/<key>/subtitles/<token>(/<filename>)` | Subtitle file downloads |

**What is blocked from outside:** the home page (`/`), login, and the entire web admin UI (`/web/...`), so you only manage the server from your home network or over Tailscale.

- Make sure no broader catch-all route for the same hostname remains underneath this path rule.
- The `Path` filter only restricts URL structure — HunSource still validates every API key and signed playback token.

The [guide of stremio-ncore-addon](https://github.com/detarkende/stremio-ncore-addon/blob/master/docs/installation-guides/beginners/remote-with-domain.md) shows how to create a tunnel with pictures, with CasaOS and buying a domain. The add-on is a different one there, and the menus of Cloudflare may have changed since, but the steps are the same.

### Cloudflare without a public address

Zero Trust can also be used as a private network, similar to Tailscale: you add the home address of the server to the tunnel (**Networking → Routes → Create route → Tunnel CIDR**), and install the Cloudflare One Client on your devices. It needs more settings, because by default it leaves out home addresses. The [official guide](https://developers.cloudflare.com/cloudflare-one/networks/connectors/cloudflare-tunnel/private-net/cloudflared/connect-cidr/) leads you through it.

## Split-DNS: direct at home, tunnelled away

When you use your own domain (such as `https://movies.yourdomain.com`) with Cloudflare Tunnel or a reverse proxy, by default even the living-room TV goes out to the internet and back to your server. **Split-DNS** (local DNS rewriting) solves this while keeping **one single add-on address** on every device.

### Why is it worth setting up?

- **Direct local playback at home (LAN / Wi-Fi).** Even 4K remuxes stream at full local network speed without touching your internet upload/download bandwidth.
- **Home streams bypass Cloudflare.** Watching at home does not pass video through Cloudflare's network and avoids extra latency.
- **One address everywhere.** As soon as you leave home Wi-Fi (mobile data, travelling), the very same `https://movies.yourdomain.com` address resolves through public DNS (Cloudflare Tunnel) — nothing has to be changed in your players.

### What you need

1. **A local DNS server** on your home network — most commonly **AdGuard Home** or **Pi-hole** (or a router with local DNS entries such as OpenWrt, UniFi, or MikroTik).
2. **A local reverse proxy with a valid HTTPS certificate** on the server (such as **Caddy**), because players connect to `https://movies.yourdomain.com` on port 443 and expect a valid certificate for that domain at home too.

### 1. Add a local DNS rewrite (AdGuard Home)

1. In AdGuard Home, open **Filters → DNS rewrites → Add DNS rewrite**.
2. Enter your domain and the **local IP address** of your server (`192.168.1.10` in the example):
   - **Domain:** `movies.yourdomain.com`
   - **Answer:** `192.168.1.10`
3. *(In Pi-hole, do the same under **Local DNS → DNS Records**.)*
4. In your **router's DHCP settings**, set the DNS server to the IP address of AdGuard Home, and **remove any secondary public DNS** (such as `8.8.8.8` or `1.1.1.1`), otherwise your TV or phone may bypass the local rewrite.

### 2. Local HTTPS proxy with a valid certificate (Caddy + Cloudflare DNS-01)

So that your server presents a valid HTTPS certificate for `movies.yourdomain.com` on your LAN too, the easiest option is **Caddy** with **DNS-01 verification**. You **do not need to open ports 80 or 443** on your router: Caddy proves domain ownership through the Cloudflare API and renews the certificate automatically.

1. In the [Cloudflare dashboard](https://dash.cloudflare.com/profile/api-tokens), create an API token from the **Edit zone DNS** template (scoped to your domain only).
2. Create a `Caddyfile` on your server:

   ```txt
   movies.yourdomain.com {
       tls {
           dns cloudflare {env.CLOUDFLARE_API_TOKEN}
       }
       reverse_proxy http://127.0.0.1:7070
   }
   ```

3. Add Caddy to your `compose.yaml` (using a Caddy image built with the `cloudflare` DNS module):

   ```yaml
   services:
     caddy:
       image: serfriz/caddy-cloudflare:latest
       restart: unless-stopped
       network_mode: host
       environment:
         CLOUDFLARE_API_TOKEN: your-dns-token
       volumes:
         - ./Caddyfile:/etc/caddy/Caddyfile:ro
         - ./caddy-data:/data
         - ./caddy-config:/config
   ```

:::note
If HunSource does not run with `network_mode: host` and instead shares a Docker network with Caddy, use `reverse_proxy http://hunsource:7070` in `Caddyfile` and publish `ports: ["443:443"]` on the Caddy container. You do not need to enable HunSource's built-in HTTPS on port 7443 in this setup.
:::

### 3. Verify that it works

- **At home (Wi-Fi / LAN):** run a DNS lookup from any device on your home network:

  ```sh
  nslookup movies.yourdomain.com
  ```

  The answer must be your server's **local IP address** (`192.168.1.10`), not a Cloudflare IP.
- **Away from home (phone with Wi-Fi turned off):** open `https://movies.yourdomain.com` — it loads through public DNS (Cloudflare Tunnel).
- **If traffic still goes via the internet:** some smart TVs, Android devices, and browsers use their own encrypted DNS (*Private DNS* / *DNS over HTTPS*) by default, bypassing your router's DHCP DNS server. Turn off Private DNS on the device for your home network (or block outbound ports 53/853 on your router for everything except AdGuard Home).

## Reverse proxy

If you already have a proxy (Caddy, Nginx, Traefik), forward it to port 7070, and set the outside address in `compose.yaml`:

```yaml
    environment:
      HUNSOURCE_PUBLIC_URL: https://movies.yourdomain.com
```
