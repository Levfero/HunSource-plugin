---
title: TorBox
description: A TorBoxon már meglévő torrentek azonnal, onnan indulnak.
---

A [TorBox](https://torbox.app) előfizetéses szolgáltatás, amely a saját szerverein tölti le a torrenteket. A HunSource nélküle is teljes értékű; ha van előfizetésed, így használja:

| A videó… | Honnan indul? |
| :--- | :--- |
| megvan a szervereden, vagy onnan kezdted nézni | a szerveredről, mint eddig |
| megvan a TorBoxon | a TorBoxról: nem foglal helyet, és nem kell seedelni |
| egyiken sincs meg | a trackerről, mint eddig, és [a TorBox is letölti](#ami-még-nincs-meg-a-torboxon) |

Ez videónként dől el: ha egy évadcsomag egyik része már a szervereden van, a többi attól még jöhet a TorBoxról.

Ami a TorBoxról indul, annál a streamlistában **⚡ TorBox** látszik. A seederek száma szerinti rendezésben ezek vannak legelöl, mert azonnal indulnak; a [Streamlistán](../stream-list/) külön szempontként is megadható. Ha a TorBox menet közben elakad, a videó többi része a torrentből jön.

## Jó tudni

- Ami megvan a TorBoxon, annak csak az azonosítóját kapja meg, a trackerfiókod adatait nem. Ami nincs meg, annál [a fiókod kulcsát is](#ami-még-nincs-meg-a-torboxon), ha ezt annál a trackernél nem kapcsolod ki.
- Amit onnan nézel, az a TorBox-fiókod listájában is megjelenik. Onnan bármikor törölheted.
- A TorBox forgalma nem a [VPN-en](../https-vpn/) megy át, mert nem torrentforgalom.

## Bekapcsolás

1. Fizess elő a TorBoxra. Az ingyenes csomag nem elég, mert abban nincs API.
2. A TorBox beállításai között másold ki az API-kulcsodat.
3. Illeszd be a **Szerver → TorBox** mezőbe, és mentsd el.
4. Ugyanitt vedd ki a pipát azoknál a trackereknél, ahonnan [a TorBox ne töltsön le](#ami-még-nincs-meg-a-torboxon). Alapból mindegyikről letölt.

A kulcs az egész szerverre szól, alapból minden felhasználó ezt használja.

## Ami még nincs meg a TorBoxon

Amit egy trackerről néztek, azt a TorBox is letölti. Ha elkészült vele, az évadcsomag többi része már onnan indul, és minden más TorBox-előfizető is eléri, trackerfiók nélkül is. A TorBox [legalább 30 napig](https://support.torbox.app/en/articles/9961332-how-long-are-torbox-files-stored-for) őrzi meg, a népszerűbbeket tovább. Ennek ára van, ezért a **Szerver → TorBox** kártyán trackerenként kikapcsolhatod:

- **A TorBox a te trackerfiókoddal tölt le.** Ehhez megkapja a `.torrent` fájlt, amelyben benne van a fiókod kulcsa. Ezt a többi előfizető nem látja.
- **Mindig a teljes torrentet tölti le,** akkor is, ha egy évadból csak egy részt néztek meg. A tracker ezt is a te letöltésednek látja, a szerveredé mellett: rontja az arányodat, és seedelned is kell. A TorBox csak az előfizetésedtől függő ideig seedel, a többi a szervered dolga. Az nCore és a HunTorrent azt is beszámítja, ha a torrentnek csak egy része van meg rajta; más trackernél érdemes bekapcsolnod a **Mindig a teljes torrentet töltse le** beállítást.
- **Nem minden tracker engedi.** A [TorBox leírása](https://support.torbox.app/en/articles/10031226-what-private-trackers-are-allowed) szerint hivatalosan egyik zárt tracker sem támogatja. Nézd meg a trackered szabályzatát, és ahol tiltja, ott kapcsold ki.

A szerver csak akkor adja át a torrentet, ha tényleg nézitek; egy belepillantás nem elég. Az 500 vagy több fájlból állókat nem adja át, mert azokat a TorBox egyetlen ZIP-be csomagolhatja, és abból nem lehet lejátszani.

**Ha nem sikerül:** a TorBox néha letölti a torrentet, de nem tudja feldolgozni, és a listáján `failed` jelenik meg mellette. A videó ilyenkor továbbra is a trackerről indul. A szerver magától nem próbálja újra, mert minden próba újabb teljes letöltés a trackernél. Ha mégis szeretnéd, töröld a torrentet a TorBox listájáról: egy nap múlva, a következő nézéskor a szerver újra átadja.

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
