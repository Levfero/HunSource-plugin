---
title: Katalógus (AIOMetadata)
description: Honnan jönnek a kezdőképernyő sávjai, a borítók és a magyar leírások.
---

A HunSource csak a **forrást** adja: azt, hogy honnan játszható le egy film. Két másik dolog is kell, hogy a lejátszódban böngészni tudj:

- **Katalógus:** a kezdőképernyő sávjai, a **Felfedezés** kategóriái és a keresés.
- **Metaadat:** a borítók, a leírások, a szereplők, az évadok és az epizódok.

Ha **Nuviót** használsz, ezek nélkül üres marad a kezdőképernyő, ezért mindenképp vegyél fel hozzá egy ilyen kiegészítőt. A Stremióban van beépített katalógus, de csak angolul.

Az [AIOMetadata](https://aiometadatafortheweebs.midnightignite.me/configure/) mindkettőt adja, ingyenes, testre szabható, és magyar leírásokat is tud. Ezt ajánljuk.

:::note
Az AIOMetadata nem a mi szolgáltatásunk, önkéntesek működtetik. A trackereidhez és a HunSource-hoz nem fér hozzá.
:::

## Kész beállítással

Van egy kész összeállításunk: magyar nyelv, 192 katalógus filmekkel, sorozatokkal és animékkel, streamingszolgáltatók szerint is.

1. Töltsd le: [aiometadata-config-levfero.json](../aiometadata-config-levfero.json). (Jobb gomb, mentés másként.)
2. Nyisd meg az [AIOMetadata Configuration oldalát](https://aiometadatafortheweebs.midnightignite.me/configure/#configuration).
3. Az **Import Configuration** gombbal töltsd be a fájlt. Ennyit kell látnod: *Imported 192 enabled catalogs*.
4. Az **Integrations** menüben add meg az **MDBList**-kulcsodat, mert a listák nagy része onnan jön, és enélkül nem enged menteni. A **Get Key** linkkel ingyen kérhetsz.
5. Kattints a **Save Configuration** gombra, és adj meg egy jelszót. Később ezzel tudod módosítani, ezért jegyezd fel.
6. A kapott **Install URL-t** vedd fel a lejátszódba, ugyanúgy, mint a HunSource címét. A Nuvióban ezt [lépésről lépésre is leírtuk](../nuvio/#a-kiegészítők-felvétele).

Nuvióhoz [magyar gyűjteményeket](../nuvio/#magyar-gyűjtemények) is ajánlunk mellé, ezek mappákba rendezik a katalógusokat.

## Egyénileg

A **Presets** oldalon kiválaszthatod, miket nézel, és hány sávot szeretnél. Utána:

- **General → Display Language:** Hungarian, hogy magyar címeket és leírásokat kapj.
- **Catalogs:** melyik sáv látszódjon, és milyen sorrendben.

Van egy kisebb összeállításunk is, 37 katalógussal, amelyhez nem kell MDBList-kulcs, és a saját beállításaid mellé is betölthető: töltsd le az [aiometadata-setup-levfero.json](../aiometadata-setup-levfero.json) fájlt, és a **Presets** oldal alján az **Import a setup** résznél add meg. A [magyar gyűjtemények](../nuvio/#magyar-gyűjtemények) ezzel nem működnek.

## Gyereknek

A **Filters → Content Rating** beállítással a katalógusból is kimaradnak a korhatáros címek. A HunSource [korhatárával](../family/) együtt a gyerek nem is látja őket, és elindítani sem tudja.
