---
title: HTTPS, VPN, távoli elérés
description: Titkosított cím a lejátszónak, rejtett IP-cím a torrenteknek, és elérés otthonon kívülről.
---

## HTTPS

Egyes lejátszók csak `https` kezdetű címet fogadnak el. A **Szerver → Titkosított kapcsolat (HTTPS)** részben három út van:

| Út | Mikor jó |
| :--- | :--- |
| **Bekapcsolás az otthoni hálózaton** | csak otthon nézed. Egy kattintás, nem kell regisztrálni |
| **Saját név, ingyen** | kívülről is el akarod érni. DuckDNS vagy myaddr névvel, a tanúsítványt a szerver intézi |
| **Saját tanúsítvány** | már van saját neved és tanúsítványod |

Az új cím a 7443-as portot használja. Bekapcsolás után ezen nyisd meg a kezelőoldalt, és innen másold ki a kiegészítő címét.

## Elérés otthonon kívülről

A legbiztonságosabb egy magánhálózat, például [Tailscale](https://tailscale.com/) vagy WireGuard: a telefonod úgy éri el a szervert, mintha otthon lennél, és semmit nem kell megnyitnod a routereden.

A másik út a saját név HTTPS-sel: ehhez a routereden a **7443-as TCP portot** kell a szerverre irányítanod. A 7070-est soha ne nyisd meg, mert az nem titkosított.

Ha fordított proxyt használsz (Caddy, Nginx, Traefik), add meg a kinti címet a `compose.yaml` fájlban:

```yaml
    environment:
      HUNSOURCE_PUBLIC_URL: https://film.pelda.hu
```

## VPN a torrentekhez

A **VPN** oldalon a szolgáltatód **WireGuard-fájlját** adhatod meg. Csak a torrentforgalom megy át rajta, a lejátszód és a kezelőoldal nem.

- Ha a VPN megszakad, a torrentek **megállnak**, és nem folytatják a saját címeddel.
- Több szervert is felvehetsz: ha az egyik egy percig nem válaszol, jön a következő.
- A **VPN ellenőrzése** gomb megmutatja, milyen címet látnak mások.
- A többi letöltő ilyenkor nem tud hozzád kapcsolódni, ezért a visszatöltés lassabb lehet.

:::caution
Nézd meg a trackered szabályzatát: van, ahol a VPN használatát előre jelezni kell.
:::
