---
title: Nuvio
description: Mi az a Nuvio, hogyan telepítsd, és hogyan vedd fel bele a HunSource-ot.
---

A [Nuvio](https://nuvio.tv/) ingyenes, nyílt forráskódú médialejátszó telefonra, tévére és számítógépre. Magában üres: te választod ki, milyen **kiegészítőkből** dolgozzon. A HunSource egy ilyen kiegészítő.

A Nuvio nem a mi programunk, ezért mindig a hivatalos oldaláról vagy áruházból töltsd le.

## Mi kell egy filmhez?

A Nuvio három dolgot rak össze, és a HunSource ebből csak az egyiket adja:

| Mi ez? | Mit látsz belőle? | Honnan jön? |
| :--- | :--- | :--- |
| **Katalógus** | a kezdőképernyő sávjai, a Felfedezés kategóriái, a kereső találatai | AIOMetadata |
| **Metaadat** | borító, leírás, szereplők, évadok és epizódok | AIOMetadata |
| **Forrás** | a lejátszható találatok listája, és maga a film | **HunSource** |

Katalógus és metaadat nélkül nincs mire rákattintani, forrás nélkül pedig nincs mit lejátszani. Ezért a Nuvióba **mindkettőt vedd fel**: az [AIOMetadatát](../catalogue/) és a HunSource-ot.

## Telepítés

| Eszköz | Honnan |
| :--- | :--- |
| Androidos telefon és tablet | [Google Play](https://play.google.com/store/apps/details?id=com.nuvio.app) vagy [APK](https://github.com/NuvioMedia/NuvioMobile/releases/latest) |
| Android TV, Google TV | [Google Play](https://play.google.com/store/apps/details?id=com.nuvio.app) vagy [APK](https://github.com/NuvioMedia/NuvioTV/releases/latest) |
| iPhone, iPad | AltStore vagy SideStore, a [hivatalos leírás](https://github.com/NuvioMedia/NuvioMobile#get-nuvio-mobile) szerint |
| Samsung és LG tévé | a [Nuvio TV Installer](https://github.com/NuvioMedia/NuvioTVSmart#get-nuvio-tv) programmal, számítógépről vagy telefonról |
| Windows, macOS, Linux | [próbaváltozat](https://github.com/NuvioMedia/NuvioDesktop/releases/latest) |

## A kiegészítők felvétele

Előbb készítsd el mindkét címet:

- **AIOMetadata:** az **Install URL**, a [katalógusról szóló oldal](../catalogue/) szerint.
- **HunSource:** a kezelőoldalán a **Lejátszó** menüben, **A kiegészítő címe** mező.

![A kiegészítő címe a Lejátszó oldalon](../../images/hu/player.webp)

Mindkettő `manifest.json`-ra végződik. Utána a Nuvióban:

1. Nyisd meg: **Beállítások → Tartalom és felfedezés → Kiegészítők**.
2. Illeszd be az AIOMetadata címét a **Kiegészítő URL-je** mezőbe, és telepítsd.
3. Ismételd meg a HunSource címével.
4. Menj vissza a kezdőképernyőre: megjelennek a sávok. Nyiss meg egy filmet, és a források között ott lesznek a HunSource találatai.

**Tévén** nem kell távirányítóval gépelned: a Kiegészítők oldalon válaszd a **Kezelés telefonról** lehetőséget, olvasd be a QR-kódot, és a telefonodon illeszd be a címeket.

:::tip
Ha a Nuvio menüi eltérnek ettől, frissítsd, vagy keresd a **Kiegészítők** (angolul **Addons**) részt. A **Bővítmények** (**Plugins**) mást jelent, oda ne ezt a címet írd.
:::

## Magyar gyűjtemények

A Nuvio kezdőképernyőjén a katalógusokat mappákba is rendezheted, ezek a **gyűjtemények**. Van egy kész összeállításunk: 10 streamingszolgáltató és 21 műfaj, magyar feliratú képekkel.

Csak a [kész AIOMetadata-beállításunkkal](../catalogue/#kész-beállítással) együtt működik, mert annak a katalógusait használja. Előbb tehát azt vedd fel. Utána nyisd meg a Nuvióban: **Beállítások → Tartalom és felfedezés → Gyűjtemények**.

**Android TV-n:**

1. Válaszd az **Importálás**, majd az **URL-ből** lehetőséget.
2. Add meg ezt a címet: `https://levfero.github.io/HunSource-plugin/nuvio-collections-levfero.json`
3. **URL lekérése**, majd **Importálás megerősítése**. A többi gyűjteményed megmarad.

**Telefonon és számítógépen:**

1. Nyisd meg a [nuvio-collections-levfero.json](../nuvio-collections-levfero.json) fájlt, és másold ki a teljes szövegét.
2. A Gyűjtemények oldalon válaszd az **Importálás** gombot, és illeszd be.

:::caution
Telefonon és számítógépen az importálás **lecseréli** a meglévő gyűjteményeidet. Ha vannak sajátjaid, előbb mentsd el őket a **JSON másolása** gombbal.
:::

## Profilok

A Nuvióban több profil is lehet, és mindegyiknek lehetnek saját kiegészítői. Gyereknek vegyél fel a HunSource-ban [külön felhasználót korhatárral](../family/), és az ő címét add meg a saját profiljában. Ehhez annál a profilnál az **Elsődleges profil kiegészítőinek használata** legyen kikapcsolva.

## Ha nem megy

- **„Nem biztonságos HTTP kapcsolat”:** kapcsold be a [HTTPS-t](../https-vpn/), és az új címet vedd fel.
- **Nem éri el a címet:** a telefon vagy a tévé ugyanazon az otthoni hálózaton van? Ha nem, olvasd el a [távoli elérést](../remote/).
- **Üres a kezdőképernyő:** hiányzik a [katalógus](../catalogue/).
- **Üres egy gyűjtemény mappája:** a [kész AIOMetadata-beállítás](../catalogue/#kész-beállítással) hiányzik, vagy más katalógusok vannak benne bekapcsolva.
- **Van adatlap, de nincs forrás:** nézd meg a [hibaelhárítást](../troubleshooting/#nincs-találat-egy-filmhez).
