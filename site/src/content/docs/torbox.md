---
title: TorBox
description: A TorBoxon már meglévő torrentek azonnal, onnan indulnak.
---

A [TorBox](https://torbox.app) előfizetéses szolgáltatás, amely a saját szerverein tölti le a torrenteket. A HunSource nélküle is teljes értékű; ha van előfizetésed, így használja:

| A torrent… | Honnan indul a videó? |
| :--- | :--- |
| már a szervereden van | a szerveredről, mint eddig |
| a TorBoxon van meg | a TorBoxról: nem foglal helyet, és nem kell seedelni |
| egyiken sincs | a trackerről, mint eddig |

Ami a TorBoxról indul, annál a streamlistában **⚡ TorBox** látszik. A seederek száma szerinti rendezésben ezek vannak legelöl, mert azonnal indulnak; a [Streamlistán](../stream-list/) külön szempontként is megadható. Ha a TorBox menet közben elakad, a videó többi része a torrentből jön.

## Jó tudni

- A TorBox csak a torrent azonosítóját kapja meg, a trackerfiókod adatait nem.
- Amit onnan nézel, az a TorBox-fiókod listájában is megjelenik. Onnan bármikor törölheted.
- A TorBox forgalma nem a [VPN-en](../https-vpn/) megy át, mert nem torrentforgalom.

## Bekapcsolás

1. Fizess elő a TorBoxra. Az ingyenes csomag nem elég, mert abban nincs API.
2. A TorBox beállításai között másold ki az API-kulcsodat.
3. Illeszd be a **Szerver → TorBox** mezőbe, és mentsd el.

A kulcs az egész szerverre szól, alapból minden felhasználó ezt használja.

## Felhasználó tracker nélkül

A **Felhasználók** oldalon mindenkinél külön beállíthatod, hogy használhatja-e a TorBoxot. Ez az [engedélyezett trackerekkel](../family/#engedélyezett-trackerek) együtt dönt:

| Tracker | TorBox | Mit kap a felhasználó? |
| :--- | :--- | :--- |
| engedélyezett | be | mindent, és ami a TorBoxon megvan, onnan indul |
| engedélyezett | ki | mindent, de mindig a trackerről |
| nem engedélyezett | be | csak azt, ami a TorBoxon megvan |
| nem engedélyezett | ki | semmit |

**Példa:** ha egy barátodnak egyetlen trackert sem engedélyezel, de a TorBoxot igen, akkor a szervered ugyanúgy megkeresi neki a filmet a trackereken, de csak a TorBoxon már meglévő találatokat mutatja meg. Letöltést és seedelést semmivel sem tud elindítani.

## Mire számíts?

- **A magyar tartalomnak csak egy része van meg náluk.** A többi ugyanúgy a trackerről indul.
- A videó a szervereden halad át, ezért otthonon kívülről nézve továbbra is az otthoni feltöltési sebességed számít.
