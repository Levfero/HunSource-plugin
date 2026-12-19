---
title: HTTPS és VPN
description: Titkosított cím a lejátszónak, és rejtett IP-cím a torrenteknek.
---

## HTTPS

Egyes lejátszók csak `https` kezdetű címet fogadnak el. A **Szerver → Titkosított kapcsolat (HTTPS)** részben három út van:

| Út | Mikor jó |
| :--- | :--- |
| **Bekapcsolás az otthoni hálózaton** | csak otthon nézed. Egy kattintás, nem kell regisztrálni |
| **Saját név, ingyen** | kívülről is el akarod érni. DuckDNS vagy myaddr névvel, a tanúsítványt a szerver intézi |
| **Saját tanúsítvány** | már van saját neved és tanúsítványod |

Az új cím a 7443-as portot használja. Bekapcsolás után ezen nyisd meg a kezelőoldalt, és innen másold ki a kiegészítő címét.

Az otthonodon kívüli elérésről külön oldal szól: [Tailscale, saját név, Cloudflare](../remote/).

## VPN a torrentekhez

A **VPN** oldalon a szolgáltatód **WireGuard-fájlját** adhatod meg. Csak a torrentforgalom megy át rajta, a lejátszód és a kezelőoldal nem.

- Ha a VPN megszakad, a torrentek **megállnak**, és nem folytatják a saját címeddel.
- Több szervert is felvehetsz: ha az egyik egy percig nem válaszol, jön a következő.
- A **VPN ellenőrzése** gomb megmutatja, milyen címet látnak mások.
- A többi letöltő ilyenkor nem tud hozzád kapcsolódni, ezért a visszatöltés lassabb lehet.

:::caution
Nézd meg a trackered szabályzatát: van, ahol a VPN használatát előre jelezni kell.
:::
