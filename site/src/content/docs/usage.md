---
title: Mindennapi használat
description: Sorrend, kinézet, torrentek, seedelés, tárhely és mentés.
---

## A streamlista

A **Streamlista** oldalon állítod be, mit látsz a lejátszóban.

![A Streamlista oldal](../../images/hu/list.webp)

- **Sorrend:** alapból a legtöbb seederrel rendelkező az első. Ami már letöltődött, vagy amit legutóbb néztél, az mindig megelőzi.
- **Felbontásonként csak a legjobbak:** ha túl hosszú a lista, minden felbontásból csak az első néhány marad.
- **Ezeket ne mutassa:** amit a tévéd nem tud lejátszani (HDR, AV1, x265), vagy amit nem szeretnél (CAM, 3D).
- **A találatok kinézete:** kész kártyák közül választhatsz, vagy sajátot készíthetsz. Az AIOStreamsből mentett sablonok is betölthetők. A megkezdett videófájloknál a letöltöttségi százalék is megjelenik.
- **Letöltött tartalmak:** a szerveren lévő letöltött és megkezdett filmek, sorozatok külön sávban (**HunSource – Letöltve**) jelennek meg a lejátszóban; itt kapcsolhatod ki, ha nincs rá szükséged.
- **Tárhely kijelzése a forráslistában:** a találatok alján megjelenő **💾 HunSource** kártya mutatja a szabad tárhelyet (vagy a fennmaradó tárhelykeretedet) és a beállított trackerek állapotát (`🟢`/`🔴`). Itt kapcsolhatod ki.

## Seedelés és törlés

Amit megnéztél, az a szerveren marad, és seedel. Naponta egyszer a szerver megnézi, mit lehet törölni, de a **Takarítás most** gombbal bármikor azonnal is lefuttathatod ezt az ellenőrzést (a **Szerver → Tárhely** és a **Torrentek** oldalon). Amit a tracker listája szerint még seedelned kell, azt **semmiképp nem törli magától**.

A **Szerver → Tárhely** részben döntöd el, meddig maradjanak meg a filmek:

| Beállítás | Mikor jó |
| :--- | :--- |
| Csak amíg seedelni kell | az alap; kevés a hely |
| Az utolsó nézés után még ennyi napig | közben újra megnézheted |
| Amíg kézzel nem törlöm | van hely, és gyűjteni szeretnél |

## Torrentek

A **Torrentek** oldalon látod, mi van a lemezen, meddig kell még seedelni, és mikor törlődik. Fent a tárhely és a forgalom áll (piros a letöltés, zöld a feltöltés), alatta a torrentek. A fülek aszerint válogatnak, mi lesz a torrenttel; kereshetsz és rendezhetsz is.

Egy sorban:

- **A kör** azt mutatja, mennyi van meg a torrentből.
- **A címkék:** a tracker neve a saját színével, a letöltött (**↓**) és a feltöltött (**↑**) mennyiség, és menet közben a sebesség. A letöltött piros, amíg tölt, sárga, ha csak az van meg, amit néztetek, és szürke, ha minden megvan.
- **Az idősávon** a fehér jel a mostani időpont, a sárga rész a hátralévő seedidő, a zöld az, ami utána a törlésig marad. Alatta a vékony sáv azt mutatja, mennyit töltöttél vissza; 100% az 1:1 arány.

Egy sorra kattintva három fül nyílik le:

- **Áttekintés:** a dátumok. A **Megtartom** jelöléssel nem törlődik magától; a **Törlés** figyelmeztet, ha még seedelned kellene.
- **Fájlok:** melyikből mennyi van meg. A **Teljes letöltés** az egész torrentet letölti, nem csak azt, amit néztél. Így többet tudsz visszatölteni.
- **Részletek:** az arány, a seedelés ideje, a kapcsolatok és a tracker válasza.

![A Torrentek oldal](../../images/hu/torrents.webp)

## Biztonsági mentés

A szerver naponta menti a beállításait, és az utolsó hét napot tartja meg. A **Szerver → Biztonsági mentés** részben letöltheted. A filmek nincsenek benne, a jelszavaid viszont igen, ezért ne oszd meg senkivel.

Visszaállítás:

```sh
docker compose stop
docker compose run --rm hunsource python -m hunsource restore MENTÉS-NEVE.zip
docker compose up -d
```

## Napló

A **Napló** oldalon minden látszik, amit a szerver csinált. Ha segítséget kérsz valakitől, innen töltsd le. Jelszó és kulcs nincs benne, filmcímek viszont igen.

Ha egy filmhez vagy részhez nincs találat, ezek a sorok mutatják meg, hol akadt el:

- **Kérés:** mit kért a lejátszó. Például `imdb tt0988824 1x5` az 1. évad 5. része.
- **Trackerek:** melyik tracker hány torrentet adott, és melyik nem válaszolt.
- **Értelmezés:** milyen IMDb-azonosítóval és részszámmal keresett a szerver. Sorozatnál a cím is ott van.
- **Találat:** hány lejátszható fájl lett belőle, és mennyi idő alatt.
- **Nem értelmezhető azonosító:** a lejátszó olyan azonosítót küldött, amelyet a szerver nem ismer.
- **Lejátszás:** melyik fájl indult el, és mennyi idő alatt jött az első adat.

Ha ugyanazt rövid időn belül újra megnyitod, csak a **Kérés** sor jelenik meg, mert a szerver a kész listát adja vissza.

## Más programok

- **[Kodi](../kodi/):** a StremHU Kodi-kiegészítőjével, az **Eszköz párosítása** oldalon.
- **[Prowlarr, Sonarr, Radarr](../torznab/):** Torznab-indexerként, a **Lejátszó** oldalon lévő adatokkal.
