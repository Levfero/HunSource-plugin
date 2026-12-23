---
title: TorBox
description: Lejátszás a TorBoxról, feltöltés trackerenkénti kapcsolóval, és hogy mit kockáztatsz vele.
---

A [TorBox](https://torbox.app) előfizetéses szolgáltatás, amely a saját szerverein tölti le a torrenteket. A HunSource nélküle is teljes értékű; ha van előfizetésed, így használja:

| A torrent… | Honnan indul a videó? |
| :--- | :--- |
| már a szervereden van | a szerveredről, mint eddig |
| a TorBoxon van meg | a TorBoxról: nem foglal helyet, és nem kell seedelni |
| egyiken sincs | a trackerről, mint eddig, és közben a szerver feltölti a TorBoxra is |

Ami a TorBoxról indul, annál a streamlistában **⚡ TorBox** látszik. Ha a TorBox menet közben elakad, a videó többi része a torrentből jön.

## Mielőtt bekapcsolod

:::caution[A trackerfiókodat kockáztathatod]
A feltöltéshez a szerver a `.torrent` fájlt adja át a TorBoxnak, **benne a trackerfiókod kulcsával**. Onnantól a TorBox a te nevedben tölt le és seedel. Több privát tracker tiltja az ilyen szolgáltatásokat, és **kitilthat érte**. Nézd meg a trackered szabályzatát, és ha nem engedi, vagy nem vagy biztos benne, kapcsold ki nála a feltöltést.
:::

- **A feltöltés alapból minden trackernél be van kapcsolva,** amint megadsz egy kulcsot. Kulcs nélkül a szerver semmit nem küld a TorBoxnak.
- A tracker a TorBox letöltését is a te fiókodhoz számolhatja, a szerveredé mellett.
- A lejátszáshoz a tracker nem kell: a TorBox csak a torrent azonosítóját kapja meg.
- A TorBox forgalma nem a [VPN-en](../https-vpn/) megy át, mert nem torrentforgalom.

## Bekapcsolás

1. Fizess elő a TorBoxra. Az ingyenes csomag nem elég, mert abban nincs API.
2. A TorBox beállításai között másold ki az API-kulcsodat.
3. Illeszd be a **Szerver → TorBox** mezőbe, és mentsd el.
4. A **Honnan töltsön fel a TorBoxra?** listában vedd ki a pipát annál a trackernél, amelyiktől nem szeretnéd.

A kulcs az egész szerverre szól, minden felhasználó ezt használja.

## Mire számíts?

- **A magyar tartalom egy része lesz csak meg náluk.** Minél többen töltenek fel, annál több.
- A csomagod korlátozza, hány torrentet tölthet egyszerre a TorBox. Ami nem fér be, az náluk várakozik.
- Hogy a feltöltött torrenteket seedeli-e a TorBox, és meddig, azt az ottani beállításod és a csomagod dönti el.
- A videó a szervereden halad át, ezért otthonon kívülről nézve továbbra is az otthoni feltöltési sebességed számít.
