---
title: Raspberry Pi és NAS
description: Mire figyelj, ha Raspberry Pi-re, Synologyra, QNAP-ra vagy más NAS-ra telepíted.
---

A HunSource ezekre is készül: nem alakít át videót, ezért kevés processzort és nagyjából 100–200 MB memóriát használ.

## Raspberry Pi

A lépések ugyanazok, mint a [Linuxos telepítésnél](../install/). Amire figyelj:

- **64 bites rendszer kell.** Raspberry Pi OS-ből a 64 bites Lite, vagy Ubuntu Server. Az `uname -m` parancsnak ezt kell kiírnia: `aarch64`.
- **Pi 4 vagy Pi 5** ajánlott, legalább 2 GB memóriával.
- **Kábellel kösd a hálózatra.** A wifi 4K-hoz sokszor kevés.
- **A filmek ne SD-kártyára kerüljenek.** A folyamatos írás elkoptatja, és lassú is. Köss rá USB 3-as SSD-t vagy merevlemezt, és [állítsd be a mappát](../install/#hova-kerülnek-a-filmek).

:::note
Az ARM64-es változatot minden kiadásnál elkészítjük, de eddig csak emulált környezetben próbáltuk, valódi Raspberry Pi-n még nem. Ha valami nem jó, nézd meg a [hibaelhárítást](../troubleshooting/).
:::

## Synology

1. Nyisd meg a **Container Managert**, azon belül a **Projekt** részt, és kattints a **Létrehozás** gombra.
2. Adj neki nevet (`hunsource`), és válassz egy mappát, például `/docker/hunsource`.
3. A forrásnál válaszd a docker-compose.yml létrehozását, és illeszd be a [telepítési oldalon](../install/) lévő tartalmat.
4. Indítsd el, majd nyisd meg: `http://a-NAS-címe:7070`.

Ha a filmeket megosztott mappába szeretnéd, a programnak írási jog kell hozzá. SSH-n belépve:

```sh
sudo chown -R 1000:1000 /volume1/docker/hunsource/data
```

## Más NAS

| Rendszer | Hol add meg a `compose.yaml` tartalmát |
| :--- | :--- |
| QNAP | Container Station → Applications → Create |
| TrueNAS | Apps → Discover Apps → Install via YAML |
| Unraid | a Compose Manager bővítmény, Add New Stack |

A NAS-okon mi még nem próbáltuk, a menük neve változatonként eltérhet. A lényeg mindenhol ugyanaz: a `compose.yaml` tartalma.

Régebbi, 32 bites ARM-os NAS-on nem fut. Ha a 7070-es port foglalt, a [hibaelhárításnál](../troubleshooting/#foglalt-a-port) megtalálod a megoldást.
