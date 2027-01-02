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
| Böngésző | [web.nuvio.tv](https://web.nuvio.tv/), előzetes változat; [engedély kell hozzá](#nuvio-a-böngészőben) |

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

## Nuvio a böngészőben

A [web.nuvio.tv](https://web.nuvio.tv/) oldalon telepítés nélkül is használhatod a Nuviót. A kiegészítőket itt is ugyanúgy veheted fel, de ha a HunSource-ot az otthoni hálózatodon vagy Tailscale-en át éred el, két dolog kell hozzá:

- **`https` cím.** A Nuvio weboldala mást nem fogad el. [Így kapcsold be.](../https-vpn/)
- **Engedély a böngésződben.** A Chrome és az Edge nem engedi, hogy egy weboldal csak úgy elérje az otthoni hálózatodat. Itt rá sem kérdez, és a Nuvio is csak annyit ír: **Nem sikerült betölteni a manifestet**.

Az engedélyt böngészőnként egyszer kell megadnod:

1. A Nuvio oldalán kattints a címsorban a cím előtti ikonra, és nyisd meg a **Webhelybeállításokat** (Edge-ben a webhely engedélyeit).
2. A **Helyi hálózat** sorban válaszd az **Engedélyezés** lehetőséget.
3. Töltsd újra a Nuvio oldalát.

## Magyar gyűjtemények

A Nuvio kezdőképernyőjén a katalógusokat mappákba is rendezheted, ezek a **gyűjtemények**. Van egy kész összeállításunk: 10 streamingszolgáltató és 22 műfaj, magyar feliratú képekkel.

Csak a [kész AIOMetadata-beállításunkkal](../catalogue/#kész-beállítással) együtt működik, mert annak a katalógusait használja. Előbb tehát azt vedd fel.

1. Töltsd le a <a href="../nuvio-collections-levfero.json" download>nuvio-collections-levfero.json</a> fájlt. A kezelőoldalon is megtalálod, a **Lejátszó** menüben.
2. Nyisd meg a [Nuvio weboldalán a **Collections** részt](https://nuvio.tv/account/collections), és lépj be azzal a fiókkal, amelyet a Nuvióban is használsz.
3. Az **Import** gombbal válaszd ki a letöltött fájlt.
4. Hagyd kijelölve az **Add as new** lehetőséget, és nyomd meg az **Add collections** gombot. A többi gyűjteményed megmarad.

:::caution
Ha egy korábbi változatunkat már betöltötted, előbb töröld azt a két gyűjteményt, különben duplán lesznek meg. Az **Overwrite** az összes gyűjteményedet lecseréli, a sajátjaidat is.
:::

**Android TV-n fiók nélkül is megy:** nyisd meg a Nuvióban a **Beállítások → Tartalom és felfedezés → Gyűjtemények** oldalt, és az **Importálás**, majd az **URL-ből** lehetőségnél add meg ezt a címet: `https://levfero.github.io/HunSource-plugin/nuvio-collections-levfero.json`

## Profilok

A Nuvióban több profil is lehet, és mindegyiknek lehetnek saját kiegészítői. Gyereknek vegyél fel a HunSource-ban [külön felhasználót korhatárral](../family/), és az ő címét add meg a saját profiljában. Ehhez annál a profilnál az **Elsődleges profil kiegészítőinek használata** legyen kikapcsolva.

## Ha nem megy

- **„Nem biztonságos HTTP kapcsolat”:** kapcsold be a [HTTPS-t](../https-vpn/), és az új címet vedd fel.
- **Nem éri el a címet:** a telefon vagy a tévé ugyanazon az otthoni hálózaton van? Ha nem, olvasd el a [távoli elérést](../remote/).
- **Üres a kezdőképernyő:** hiányzik a [katalógus](../catalogue/).
- **Üres egy gyűjtemény mappája:** a [kész AIOMetadata-beállítás](../catalogue/#kész-beállítással) hiányzik, vagy más katalógusok vannak benne bekapcsolva.
- **Van adatlap, de nincs forrás:** nézd meg a [hibaelhárítást](../troubleshooting/#nincs-találat-egy-filmhez).
