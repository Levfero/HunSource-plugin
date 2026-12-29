---
title: Seedelés, tárhely és takarítás
description: Hit and run védelem, megőrzési szabályok, kézi takarítás, Torrentek oldal, sávszélesség és biztonsági mentés.
---

A HunSource ügyel a trackerfiókjaidra: amit megnéztél, az újraindítás után is tovább seedel, és a szerver magától csak azt törli, amiről biztosan tudja, hogy már nem kell seedelni.

## Hit and run védelem

A szerver nem saját stopperrel tippel, hanem **közvetlenül a tracker saját hit and run listáját kérdezi le**:

- **Amit a tracker még kér, azt semmiképp nem törli magától** — akkor sem, ha betelt a globális tárhelykorlát.
- **Ha egy tracker éppen nem válaszol** vagy nem olvasható a listája, arról a trackerről **semmit nem töröl** addig, amíg újra nem kap választ.
- **3 napos védelmi ablak ismeretlen státusznál:** egy új letöltés néha késve jelenik meg a tracker listáján.
  - Ha a torrent már szerepelt a tracker listáján (vagy a tracker teljes listáján „rendezve” státusszal szerepel, mint az nCore-nál és a HunTorrentnél), akkor amint letelt a seedelés (és a megőrzési idő), a következő napi vagy kézi takarítás azonnal törölheti.
  - Ha még sosem látta a tracker listáján, akkor **3 napig** mindenképp megtartja, hogy biztosan ne törölje ki idő előtt.
- Ha egy trackernél saját felelősségre mégis ki akarod kapcsolni ezt a védelmet, a **Trackerek** oldalon a **Hit and run** résznél teheted meg.

## Megőrzés és napi takarítás

A **Szerver → Tárhely** kártyán állíthatod be, meddig maradjanak a lemezen a már nem seed-köteles filmek:

![Tárhely, napi takarítás és biztonsági mentés a Szerver oldalon](../../images/hu/server.webp)

| Beállítás | Hogyan működik? | Mikor jó? |
| :--- | :--- | :--- |
| **Csak amíg seedelni kell** | Alapértelmezett. Amint a tracker elengedi (és épp senki nem nézi), a következő napi vagy kézi takarítás törli. | Kis tárhelyű gépen (pl. 128–256 GB SSD). |
| **Az utolsó nézés után még ennyi napig** | A megadott ideig (például `14` nap) megmarad, így újra megnézhető vagy folytatható. | Általános otthoni használatra. |
| **Amíg kézzel nem törlöm** | Magától csak akkor töröl, ha a globális tárhelykorlát is be van kapcsolva. | Nagy NAS-on, ha gyűjteni szeretnél. |

Amelyik szervert a mostani alapbeállítás előtt telepítették, ott frissítés után is a `14` nap marad, amíg át nem állítod.

További két beállítás ugyanitt:
- **Legfeljebb ennyi helyet foglaljon (GiB):** ha az összes letöltött torrent túllépi ezt a méretet, a takarítás a legrégebben nézett, már nem seed-köteles torrenteket a megőrzési idő előtt is törli, amíg a korlát alá nem csökken.
- **Amit épp néz valaki, az nem törlődik.** Ha a takarításkor lenne esedékes, a szerver megvárja a lejátszás végét, és utána törli. Szünet közben sem tűnik el: a lejátszást akkor tekinti befejezettnek, ha fél órája senki nem olvasta a torrentet.
- **A napi törlés ideje:** alapból hajnali `04:00`. Ha a szerver akkor nem futott, a következő indulás után 10 perccel pótolja.

**Példa:** `14` napos megőrzés és `200` GiB globális korlát mellett a filmek két hétig megmaradnak, de ha egy mozis hétvége után 240 GiB gyűlik össze, a hajnali takarítás törli a legrégebbi, már letelt seedelésű filmeket, amíg 200 GiB alá nem megy.

## Kézi takarítás azonnal

Nem kell megvárnod a hajnali takarítást: a **Takarítás most** gombbal (a **Szerver → Tárhely** és a **Torrentek** oldalon is megtalálod) bármikor azonnal lefuttathatod ugyanazt az ellenőrzést.

- Ugyanúgy megkérdezi a trackerek hit and run listáját, és **nem töröl semmit**, amit még seedelni kell vagy ami „Megtartom” jelölésű.
- A gomb mellett rögtön kiírja, hány torrent törlődött (vagy hogy nem volt törölhető torrent).

## A Torrentek oldal kezelése

A **Torrentek** oldalon felül látod, mi foglalja a lemezt és mennyi a szabad hely, mellette pedig a le- és feltöltés grafikonját arról az időről, amióta az oldalt megnyitottad.

A lista fölötti fülekkel szűrhetsz. Mindegyiken ott van, hány torrent tartozik oda (keresés közben az, hogy hány találat); az üres fülek nem látszanak:

| Fül | Mi van benne? |
| :--- | :--- |
| **Mindegyik** | Minden torrent. |
| **Még seedelni kell** | Amit a tracker még kér. |
| **Még nem tudni** | Amiről a tracker még nem mondta meg, hogy kell-e seedelni. |
| **Magától törlődik** | Amit már nem kell seedelni, és a takarítás töröl, ha letelt a megőrzési ideje. Ide tartozik az is, amelyiknek a trackerénél kikapcsoltad a **Hit and run** figyelését. |
| **Kézzel törölhető** | Amit már nem kell seedelni, de az ideje miatt nem törlődik, mert nincs beállítva megőrzési idő. Ha a szerver tárhelykorlátja betelik, a takarítás ezek közül is töröl. |
| **Megtartom** | Amit kivettél az automatikus törlés alól. |
| **Éppen forgalmaz** | Amit most néznek, letöltenek vagy visszatöltenek. |

A fülek alatt kereshetsz (**név, tracker vagy felhasználó** szerint) és rendezhetsz.

![A Torrentek oldal a tárhellyel, a forgalommal, a fülekkel és a keresővel](../../images/hu/torrents.webp)

Egy sorban ezeket látod:
- **Karika:** hány százalék van letöltve.
- **Címkék:** a tracker neve, a letöltött (**↓**) és a feltöltött (**↑**) mennyiség, és a sebesség, ha éppen forgalmaz. A letöltött piros, amíg töltődik, sárga, ha csak a megnézett rész van meg, és szürke, ha az egész.
- **Idősáv:** a fehér vonás a mostani pillanat, a sárga rész a hátralévő seedelés, a zöld pedig az, ameddig utána még megmarad. Ha a tracker nem mondta meg pontosan, meddig kell seedelni, a sáv egyszínű a legkorábbi törlésig.
- **Visszatöltve:** az alsó, vékony sáv. A 100% azt jelenti, hogy annyit töltöttél fel, amennyi a lemezen van belőle.

Egy torrentre kattintva három fül nyílik le.

**Áttekintés:** itt van, mikor nézték utoljára, meddig kell seedelni, és legkorábban mikor törlődik. A seedelés vége azzal számol, hogy a szerver közben végig fut.
- **Megtartom:** kivétel az automatikus törlés alól — magától soha nem törlődik.
- **Törlés:** ha a tracker szerint még seedelni kellene (vagy nem tudni biztosan), a gomb külön figyelmeztetést dob, és csak második megerősítés után (**Törlés mégis**) törli.

**Fájlok:** a torrent fájljai, mindegyiknél a letöltött százalékkal.
- **Teljes letöltés:** az egész torrentet letölti (pl. egy évadcsomag minden részét), nem csak a nézett epizódot. Akkor hasznos, ha javítani szeretnéd a visszatöltési arányodat.

**Részletek:** a visszatöltött adatmennyiség, arány, seedelési idő, ki indította el, kapcsolódó seederek és letöltők, és a tracker válasza.

## Sávszélesség és kapcsolatok

A **Szerver → Torrentforgalom** résznél kordában tarthatod a hálózati terhelést:

- **Letöltés / Feltöltés (Mbit/s):** üresen nincs korlát. *Példa:* ha 100 Mbit/s feltöltésed van és videóhívás közben akad a net, adj meg `80` Mbit/s feltöltési korlátot (~80%). Ne feledd: 8 Mbit/s ≈ 1 MB/s.
- **Kapcsolatok száma:** alapból `300`. Ha egy gyengébb otthoni router sok kapcsolatnál belassul, vedd vissza `100`–`150`-re.
- **Kapcsolódás a többi letöltőhöz:** port (alapból `6881`), UPnP, titkosítás és uTP. Ha a routereden megnyitod a `6881`-es portot TCP-n és UDP-n is, több letöltő tud hozzád kapcsolódni, így gyorsabb a visszatöltés. *(Bekapcsolt [VPN](../https-vpn/) mellett ezek nem számítanak, minden a VPN-alagúton megy.)*

## Biztonsági mentés és napló

- **Biztonsági mentés** (**Szerver → Biztonsági mentés**): a szerver naponta (és minden adatbázis-frissítés előtt) ZIP mentést készít a felhasználókról, beállításokról, trackerfiókokról, előzményekről és tanúsítványokról (a letöltött filmek nincsenek benne). Az utolsó 7 nap mentése megmarad, és a **Mentés most** gombbal azonnal is készíthetsz egyet. A visszaállítás lépéseit a [Mindennapi használat](../usage/#biztonsági-mentés) oldalon találod.
- **Napló** (**Napló** oldal): kereshető, szűrhető (**Csak a hibák és figyelmeztetések**) és letölthető. Jelszó, süti és API-kulcs sosem kerül bele.
