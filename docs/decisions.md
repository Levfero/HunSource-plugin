# Döntések

Egy bekezdés döntésenként: mi lett, és miért. Megváltozott döntésnél a régit írd át, a története a Gitben megvan.

## Új kódbázis, azonos technológia

A StremHU Source szerkezetén kellett változtatni, nem a nyelvén: 33 moduljából 24 egyetlen függőségi körben
volt. A Python, a FastAPI, a libtorrent és az SQLite bevált, és a működés megszerzett ismeretei így átvihetők.

## Egy folyamat

Egy háztartás igényét egy folyamat kiszolgálja. A külön letöltőfolyamat üzenetváltást, állapotegyeztetést és
két indítási sorrendet jelentene, haszon nélkül. A szerver `uvicorn`.

## Python 3.13

A libtorrent 2.1.3 kész csomagja 3.13-ig létezik; 3.14-hez fordítani kellene.

## httpx2

A `httpx` utódja. A Starlette tesztkliense a régit már elavultnak jelzi.

## Géppel ellenőrzött modulhatárok

A szóban rögzített szabály idővel elkopik. Az `import-linter` hibát jelez, ha egy terület a másik belsejébe nyúl,
ha függőségi kör keletkezne, vagy ha egy új terület nincs besorolva.

## A torrent csak olvasáskor kerül a motorba

Kért darab nélkül a libtorrent „csak feltöltőként” mutatkozik be, és a seederek erre bontják a kapcsolatot. Egy
lejátszó szokásos HEAD kérése után így a lejátszás nem indult el. Ugyanezért marad kikapcsolva a
`close_redundant_connections`: szünet és tekerés után a kapcsolatok megvannak. Mindkettőre teszt van.

## Nézés és seedelés között újrafelvétellel váltunk

A libtorrent nem kapcsolódik vissza azokhoz a seederekhez, akiket „kész” torrentnél egyszer elengedett; a korábbi
projektben ez 120 másodperces leállást okozott. A torrent kivétele és visszatétele tiszta lapot ad, és egyetlen
művelet oldja meg vele az újraindítás utáni folytatást, a seederek elengedését és az elveszett kapcsolatok
helyreállítását.

## Torrentenként külön mappa és állapotfájl

Ugyanaz a kiadás két trackeren azonos nevű, de külön torrent lehet. Közös mappában egymás fájljait írnák, és az egyik
törlése a másik adatait is vinné. Az állapot azért fájl és nem adatbázissor, mert a libtorrent saját, önmagában
teljes formátuma, és sérülés esetén csak egyetlen torrentet érint.

## Törölni csak a tracker szavára szabad

A seedelési kötelezettséget a tracker tartja nyilván, ezért az ő listája dönt, nem a saját időmérésünk. Ha a lista
nem olvasható, semmi nem törlődik. Három napig akkor sem, ha a tracker nem jelez kötelezettséget: a friss letöltés
késve is megjelenhet a listán. A tárhelykorlát ezeket nem írhatja felül, inkább teljen meg a lemez.

## Búcsú a trackerektől leállás előtt

A libtorrent a munkamenet bontásakor legfeljebb 5 másodpercig vár a trackerekre, közben fogja a GIL-t. Ezért a
motor előbb szüneteltet, és az eseményekből követi, mikor válaszolt minden tracker.

## A lejátszási link nem jár le

A Stremio és a Nuvio „Folytatás” listája hetekkel később is az elmentett linket használja. A link csak a
felhasználó API-kulcsával együtt ér valamit. A formátum a StremHU Source-éval egyezik, így azonos aláírókulccsal a
régi linkek is értelmezhetők.

## Nincs adatbázis-migráció az első kiadásig

A táblák induláskor jönnek létre. Az első olyan kiadás előtt, amelynek az adatait meg kell őrizni, migrációs
eszköz kell.

## A trackerjelszó olvashatóan áll az adatbázisban

A belépéshez az eredeti jelszó kell, a mellette tárolt kulccsal titkosítás pedig csak látszatvédelem volna. Az
adatmappát kell védeni.
