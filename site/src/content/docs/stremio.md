---
title: Stremio
description: Mi az a Stremio, hogyan telepítsd, és hogyan vedd fel bele a HunSource-ot.
---

A [Stremio](https://www.stremio.com/) ingyenes médialejátszó számítógépre, telefonra és okostévére. A Nuvióhoz hasonlóan **kiegészítőkkel** (angolul **Addons**) bővíthető, és a HunSource egy ilyen kiegészítő.

A Stremio nem a mi programunk, ezért mindig a hivatalos oldaláról vagy áruházból töltsd le.

## Hogyan működik?

A Stremio a beépített katalógusával (**Cinemeta**) magától is megjeleníti a filmeket és sorozatokat (angol címekkel és leírásokkal), de forrást nem ad hozzájuk: azt a HunSource biztosítja.

Nagy előnye a **Stremio-fiók**: ha egyszer belépsz egy ingyenes fiókkal, és felveszed a HunSource-ot például számítógépen vagy telefonon, a kiegészítő automatikusan szinkronizálódik a tévédre és a többi eszközödre is.

## Telepítés

| Eszköz | Honnan |
| :--- | :--- |
| Windows, macOS, Linux | a [hivatalos letöltési oldalról](https://www.stremio.com/downloads) (Linuxon Flatpak is elérhető) |
| Androidos telefon és tablet | [Google Play](https://play.google.com/store/apps/details?id=com.stremio.one) vagy APK a [hivatalos oldalról](https://www.stremio.com/downloads) |
| Android TV, Google TV | [Google Play](https://play.google.com/store/apps/details?id=com.stremio.one) vagy Android TV APK a [hivatalos oldalról](https://www.stremio.com/downloads) |
| Samsung tévé (2019-től) | Samsung Apps áruházból |
| LG tévé (2020-tól) | LG Content Store áruházból |
| iPhone, iPad, böngésző | [Stremio Web](https://web.stremio.com/) Safariban vagy más böngészőben (a HunSource közvetlen HTTP/HTTPS streamet ad, így külön háttérszerver nélkül is elindul) |

## A HunSource felvétele

Nyisd meg a HunSource kezelőoldalát a szerver hálózati címén (ne `localhost`-on, ha más eszközről is néznéd), és lépj a **Lejátszó** oldalra.

![A Stremio kártya és a kiegészítő címe a Lejátszó oldalon](../../images/hu/player.webp)

### Egy kattintással

Ha ugyanazon az eszközön van telepítve a Stremio, amelyiken a HunSource kezelőoldalát megnyitottad:

1. A **Lejátszó** oldalon, a **Stremio** kártyán kattints a **Megnyitás Stremióban** gombra.
2. A Stremio megnyitja a HunSource adatlapját: kattints a **Telepítés** (**Install**) gombra.

### Kézzel, vagy másik eszközről

1. A **Lejátszó** oldalon másold ki **A kiegészítő címe** mező tartalmát (`manifest.json`-ra végződik).
2. A Stremióban nyisd meg a **Kiegészítők** (**Addons**) menüt.
3. Illeszd be a címet a keresőmezőbe (vagy a **Kiegészítő hozzáadása** / **Add Addon** mezőbe), és nyomj Entert.
4. A megjelenő ablakban kattints a **Telepítés** (**Install**) gombra.

:::tip
**Tévén** nem kell a távirányítóval bemásolnod a címet: lépj be ugyanazzal a Stremio-fiókkal telefonon vagy számítógépen, vedd fel ott a HunSource-ot, és a tévén magától megjelenik.
:::

## Magyar katalógus és leírások

A Stremio alapértelmezett katalógusa angol nyelvű. Ha magyar filmcímeket, magyar leírásokat és több sávot szeretnél, ugyanúgy felveheted mellé az [AIOMetadatát](../catalogue/) is.

## Más Stremio-kompatibilis programok

Mivel a HunSource szabványos Stremio-kiegészítő címet (`manifest.json`) ad, más olyan programokba és aggregátorokba is felvehető, amelyek Stremio-kiegészítőket fogadnak — például az **AIOStreams** mögé. A HunSource **Streamlista** oldalán az AIOStreams kártyasablonjai is betölthetők.

## Ha nem megy

- **Nem fogadja el a címet (Stremio Web vagy tévé):** a böngészős Stremio és több tévéalkalmazás csak `https` címet enged meg. Kapcsold be a [HTTPS-t](../https-vpn/), és az új címet vedd fel.
- **Csak ezen a gépen működik, tévén nem:** ellenőrizd, hogy nem `localhost` címmel vetted-e fel, és a tévé ugyanazon a hálózaton van-e. Otthonon kívüli használathoz nézd meg a [távoli elérést](../remote/).
- **Nincs találat egy filmhez:** nézd meg a [hibaelhárítást](../troubleshooting/#nincs-találat-egy-filmhez).
