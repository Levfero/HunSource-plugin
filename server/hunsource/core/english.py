"""The English texts of the server, by the Hungarian ones in the code.

`tests/test_texts.py` tells what is missing, and what is not needed any more.
"""

ENGLISH: dict[str, str] = {
    # Logging in, users
    "Jelentkezz be.": "Please log in.",
    "Ehhez rendszergazdai jog kell.": "Only an administrator may do this.",
    "Hiányzik az {header} fejléc.": "The {header} header is missing.",
    "Hibás felhasználónév vagy jelszó.": "Wrong user name or password.",
    "Hibás jelszó.": "Wrong password.",
    "Túl sok hibás próbálkozás, várj fél percet.": "Too many failed attempts, wait half a minute.",
    "A jelszó legalább {count} karakter legyen.": "The password must have at least {count} characters.",
    "A felhasználónév 1–{count} karakter lehet.": "The user name can have 1–{count} characters.",
    "Ez a felhasználónév már foglalt.": "This user name is already taken.",
    "Nincs ilyen felhasználó.": "There is no such user.",
    "A saját fiókodat nem törölheted.": "You cannot delete your own account.",
    "Legalább egy rendszergazdának maradnia kell.": "At least one administrator has to remain.",
    "A szerver már be van állítva.": "The server has already been set up.",
    "A megadott API-kulcs érvénytelen.": "The API key is not valid.",
    "Túl sok eszköz vár párosításra, próbáld pár perc múlva.": (
        "Too many devices are waiting to be paired, try again in a few minutes."
    ),
    "Túl sok hibás kód, várj egy percet.": "Too many wrong codes, wait a minute.",
    "Nincs ilyen kód, vagy már lejárt.": "There is no such code, or it has expired.",
    # Trackers
    "Nincs beállított tracker.": "No tracker is set up.",
    "Nincs engedélyezett tracker a fiókodhoz.": "No tracker is allowed for your account.",
    "Ez a tracker nálad nem érhető el.": "This tracker is not available for your account.",
    "Amit találtam, az most nem játszható le a TorBoxról, a trackere pedig nálad nem érhető el.": (
        "What was found cannot be played from TorBox right now, "
        "and its tracker is not available for your account."
    ),
    "Ez most nem játszható le a TorBoxról, a trackere pedig nálad nem érhető el.": (
        "This cannot be played from TorBox right now, and its tracker is not available for your account."
    ),
    "Ismeretlen tracker: {tracker}": "Unknown tracker: {tracker}",
    "Nincs beállított fiók: {tracker}": "No account is set up: {tracker}",
    "A(z) {tracker} most nem érhető el.": "{tracker} is not available right now.",
    "A(z) {tracker} nem válaszolt időben.": "{tracker} did not answer in time.",
    "A(z) {tracker} többször hibázott, ezért két percig kihagyom.": (
        "{tracker} has failed several times, so it is left out for two minutes."
    ),
    "A(z) {tracker} nem adta oda a .torrent fájlt.": "{tracker} did not give the .torrent file.",
    "A(z) {tracker} most nem tud beléptetni.": "Logging in to {tracker} does not work right now.",
    "A(z) {tracker} nem fogadta el a bejelentkezési adatokat.": "{tracker} did not accept the login.",
    "{message} 10 percig nem próbálom újra.": "{message} It will not be tried again for 10 minutes.",
    "A süti lejárhatott: lépj be újra a böngésződben, és add meg az újat.": (
        "The cookie may have expired: log in again in your browser, and enter the new one."
    ),
    "A HunTorrentre csak böngészőben lehet belépni. Add meg annak a sütijét.": (
        "It is only possible to log in to HunTorrent in a browser. Enter the cookie of that."
    ),
    "A HunTorrent váratlan oldalt adott, ezért nem tudni, jó-e a süti. (HTTP {status})": (
        "HunTorrent has sent an unexpected page, so it is not known if the cookie is good. (HTTP {status})"
    ),
    "A HunTorrent seedkötelezettség-listája nem olvasható.": (
        "The hit and run list of HunTorrent cannot be read."
    ),
    "Ez nem süti. Ilyesminek kell lennie: nev=ertek; masiknev=masikertek": (
        "This is not a cookie. It should look like this: name=value; othername=othervalue"
    ),
    "Add meg a jelszót is.": "Enter the password too.",
    "Nincs ilyen mentés.": "There is no such backup.",
    "Ez a korhatárod fölött van ({max_age} év).": "This is above your age limit ({max_age} years).",
    "Ennek nem ismert a korhatára, ezért nálad nem játszható le.": (
        "Its age rating is not known, so you cannot play it."
    ),
    "Korhatárral ez nem érhető el.": "This is not available with an age limit.",
    "A korhatárhoz TMDb-kulcs kell, a Szerver oldalon adhatod meg.": (
        "The age limit needs a TMDb key, which you can enter on the Server page."
    ),
    "Előbb kapcsold be a VPN-t.": "Turn the VPN on first.",
    "A VPN most nem kapcsolódik.": "The VPN is not connected now.",
    "A VPN-en át most nem érhető el az internet.": "The internet cannot be reached through the VPN now.",
    "Ez nem a HunSource mentése.": "This is not a backup of HunSource.",
    "A mentés sérült, nem olvasható.": "The backup is damaged, it cannot be read.",
    "Ezt a mentést a HunSource egy újabb változata készítette. Előbb frissíts.": (
        "This backup was made by a newer version of HunSource. Update first."
    ),
    "A szerver még fut. Állítsd le, és próbáld újra.": "The server is still running. Stop it, and try again.",
    "A(z) {tracker} belépés után is a bejelentkező oldalt adja.": (
        "{tracker} keeps showing the login page even after logging in."
    ),
    "A(z) {tracker} listája nem olvasható: {url}": "A list of {tracker} cannot be read: {url}",
    "A(z) {tracker} oldala megváltozott, a találatok nem olvashatók.": (
        "The site of {tracker} has changed, the results cannot be read."
    ),
    "A(z) {tracker} válasza túl nagy.": "The answer of {tracker} is too large.",
    "A(z) {tracker} idegen címre irányított át.": "{tracker} redirected to a different site.",
    "A tracker oldala megváltozott, ez hiányzik róla: {what}": (
        "The site of the tracker has changed, this is missing: {what}"
    ),
    "A FileList bejelentkező oldala megváltozott.": "The login page of FileList has changed.",
    "A FileList letöltési listája nem olvasható.": "The download list of FileList cannot be read.",
    "A FileList letöltési listáján ismeretlen állapot van.": (
        "There is an unknown state in the download list of FileList."
    ),
    "A Majomparádé hit and run listája nem olvasható.": "The hit and run list of Majomparádé cannot be read.",
    "Az nCore váratlan választ adott.": "nCore gave an unexpected answer.",
    "Az nCore adatlapja most nem érhető el.": "The details page of nCore is not available right now.",
    "Az nCore hit and run listája nem olvasható.": "The hit and run list of nCore cannot be read.",
    "A kétlépcsős azonosítás titkos kulcsa hibás.": "The secret key of the two-factor login is wrong.",
    # Searching
    "A katalógusok most nem válaszolnak, próbáld újra.": "The catalogues are not answering, try again.",
    "Ehhez az azonosítóhoz egyik katalógus sem ad címet.": "No catalogue knows a title for this identifier.",
    "Ismeretlen azonosító.": "Unknown identifier.",
    "Ismeretlen médiaazonosító.": "Unknown media identifier.",
    "A beállításaid mind a(z) {count} találatot elrejtik.": (
        "Results found: {count}, but your preferences hide all of them."
    ),
    "A TMDb most nem érhető el, így a kulcs nem ellenőrizhető.": (
        "TMDb is not available right now, so the key cannot be checked."
    ),
    "A TMDb nem fogadta el ezt a kulcsot.": "TMDb did not accept this key.",
    # The stream list and the subtitles in the player
    "Saját trackereid torrentjei, letöltés közben lejátszva.": (
        "The torrents of your own trackers, played while they are downloading."
    ),
    "HunSource – Letöltve": "HunSource – Downloaded",
    "🇭🇺 Magyar": "🇭🇺 Hungarian",
    "🇬🇧 Angol": "🇬🇧 English",
    "🇯🇵 Japán": "🇯🇵 Japanese",
    "🇰🇷 Koreai": "🇰🇷 Korean",
    "🇩🇪 Német": "🇩🇪 German",
    "🇫🇷 Francia": "🇫🇷 French",
    "🇪🇸 Spanyol": "🇪🇸 Spanish",
    "🇮🇹 Olasz": "🇮🇹 Italian",
    "Letöltve": "Downloaded",
    "Legutóbb használt": "Used last time",
    "Magyar felirat": "Hungarian subtitles",
    "Alap": "Standard",
    "Tömör": "Short",
    "Klasszikus": "Classic",
    "Mozi": "Cinema",
    "Felbontás": "Resolution",
    "Forrás": "Source",
    "Kódolás": "Codec",
    "HDR vagy Dolby Vision": "HDR or Dolby Vision",
    "Hang formátuma": "Sound format",
    "Hangcsatornák": "Sound channels",
    "A hang nyelvei": "Languages of the sound",
    "A hang nyelvei zászlóval": "Languages of the sound with flags",
    "A hang nyelveinek zászlói": "Flags of the languages of the sound",
    "A hang nyelveinek kódjai": "Codes of the languages of the sound",
    "A feliratok nyelvei": "Languages of the subtitles",
    "A feliratok nyelveinek zászlói": "Flags of the languages of the subtitles",
    "Van magyar felirata": "Has Hungarian subtitles",
    "Cím": "Title",
    "Év": "Year",
    "Évad és rész": "Season and episode",
    "Több részes torrent": "Torrent with several episodes",
    "A fájl neve": "Name of the file",
    "A torrent neve": "Name of the torrent",
    "A fájl mérete": "Size of the file",
    "A torrent mérete": "Size of the torrent",
    "Seederek száma": "Number of seeders",
    "Trackerek": "Trackers",
    "Kiadó csapat": "Release group",
    "Streamingszolgáltató": "Streaming service",
    "Különleges változat": "Special edition",
    "A torrent kora": "Age of the torrent",
    "Letöltve, vagy a TorBoxon megvan": "Downloaded, or TorBox has it",
    "Letöltöttség (%)": "Downloaded (%)",
    "Ezt nézted legutóbb": "You watched this last",
    "A „Letöltve” vagy a „TorBox” szó": "The word “Downloaded” or “TorBox”",
    "A „Legutóbb használt” szöveg": "The text “Used last time”",
    "A „Magyar felirat” szöveg": "The text “Hungarian subtitles”",
    "Hiba a sablonban, itt: „{near}”. A hiba: {problem}.": "Error in the template at “{near}”: {problem}.",
    "túl sok egymásba ágyazott rész": "too many parts within each other",
    "hiányzik a vége: {end}": "its end is missing: {end}",
    "itt egy adat nevének kell állnia": "the name of a field has to be here",
    "itt egy módosító nevének kell állnia": "the name of a modifier has to be here",
    "hibás érték a zárójelben": "wrong value in the brackets",
    "ide ez kell: {end}": "this is needed here: {end}",
    "Mellékelt": "Included",
    "Másik forrásból - {tracker}": "From another source - {tracker}",
    "{origin}{number} (konvertált){forced}": "{origin}{number} (converted){forced}",
    "Ez a fájl nem felirat.": "This file is not a subtitle.",
    "Ez a felirat egy másik torrentben van, nem abban, amit nézel.": (
        "This subtitle is in another torrent, not in the one you are watching."
    ),
    "A felirat túl nagy az átalakításhoz.": "The subtitle is too large to be converted.",
    "A VPN most nem kapcsolódik: új letöltés nem indul, csak az megy, ami már megvan.": (
        "The VPN is not connected: no new download starts, only what is already there can be played."
    ),
    "Betelt a tárhelykereted ({used} / {limit} GiB): új letöltés nem indul, csak az megy, ami már megvan.": (
        "Your storage limit is full ({used} / {limit} GiB): "
        "no new download starts, only what is already there can be played."
    ),
    (
        "A tárhelykeretedből {left} GiB maradt ({used} / {limit} GiB), "
        "ezért a nagyobb találatok rejtve vannak."
    ): "{left} GiB of your storage limit is left ({used} / {limit} GiB), so larger results are hidden.",
    "🟢 {free} szabad a szerveren\n📦 {used} letöltött torrent": (
        "🟢 {free} free on the server\n📦 {used} downloaded torrents"
    ),
    "{bar} {pct}%\n📦 {used} / {limit} · {dot} {left} szabad": (
        "{bar} {pct}%\n📦 {used} / {limit} · {dot} {left} free"
    ),
    # Playing and downloading
    "Egyszerre legfeljebb {count} lejátszás mehet.": "Playing at the same time is limited to {count}.",
    "Elérted a tárhelykeretedet ({limit} GiB).": "You have reached your storage limit ({limit} GiB).",
    "Érvénytelen lejátszási link.": "This playback link is not valid.",
    "A kért tartomány nem szolgálható ki.": "The requested range cannot be served.",
    "Ez a torrent már nem érhető el, keresd meg újra.": (
        "This torrent is not available any more, search for it again."
    ),
    "A torrentben nincs ilyen fájl.": "There is no such file in the torrent.",
    "A letöltött .torrent fájl hibás.": "The downloaded .torrent file is damaged.",
    "Nem érkezik adat a torrenthálózatból.": "No data is arriving from the torrent network.",
    "A letöltött adat nem olvasható.": "The downloaded data cannot be read.",
    "A letöltött fájlok nem ugyanazon a köteten vannak.": "The downloaded files are not on the same volume.",
    "A torrent állapota most nem menthető.": "The state of the torrent cannot be saved right now.",
    "A szerver leáll.": "The server is stopping.",
    # Deleting
    "Nincs ilyen torrent.": "There is no such torrent.",
    "Nem deríthető ki, hogy kell-e még seedelni.": "It is not known whether it still has to be seeded.",
    "A tracker szerint ezt még seedelni kell.": "According to the tracker it still has to be seeded.",
    "Ezt a torrentet most nézi valaki, vagy épp az imént nézte. Próbáld egy perc múlva.": (
        "Somebody is watching this torrent, or was just now. Try again in a minute."
    ),
    # VPN
    "Előbb adj meg egy VPN-szervert.": "Add a VPN server first.",
    "Nincs ilyen VPN-szerver.": "There is no such VPN server.",
    "Legfeljebb {count} szerver adható meg.": "No more than {count} servers can be added.",
    "Az utolsó szerver csak kikapcsolt VPN mellett törölhető.": (
        "The last server can only be deleted while the VPN is off."
    ),
    "Nincs megadva VPN-szerver, a torrentforgalom áll.": (
        "There is no VPN server, so the torrents are stopped."
    ),
    "A VPN-szerver nem válaszol: {server}.": "The VPN server does not answer: {server}.",
    "A VPN programja leállt, újraindítom.": "The program of the VPN has stopped, it is being restarted.",
    "A VPN programja (wireproxy) nem indítható el.": "The program of the VPN (wireproxy) cannot be started.",
    "A VPN váratlan hibával leállt.": "The VPN has stopped because of an unexpected error.",
    "Ez túl hosszú, nem WireGuard-konfiguráció.": "This is too long, it is not a WireGuard configuration.",
    "Ez nem WireGuard-konfiguráció: hiányzik az [Interface] vagy a [Peer] rész.": (
        "This is not a WireGuard configuration: the [Interface] or the [Peer] part is missing."
    ),
    "A konfigurációban csak egy [Interface] és egy [Peer] rész lehet.": (
        "The configuration can only have one [Interface] and one [Peer] part."
    ),
    "A WireGuard-konfigurációban hiányzik vagy hibás ez a mező: {name}.": (
        "This field of the WireGuard configuration is missing or wrong: {name}."
    ),
    # HTTPS
    "A HTTPS nem indítható el.": "HTTPS cannot be started.",
    "A {port}-es port foglalt, ezért a HTTPS nem indítható el.": (
        "Port {port} is already in use, so HTTPS cannot be started."
    ),
    "Még nincs tanúsítvány.": "There is no certificate yet.",
    "Ez túl hosszú, nem tanúsítvány.": "This is too long, it is not a certificate.",
    "A tanúsítvány vagy a kulcsa hibás, vagy nem tartoznak össze.": (
        "The certificate or its key is wrong, or they do not belong together."
    ),
    "A helyi tanúsítványt adó szolgáltatás most nem érhető el.": (
        "The service that gives the local certificate is not available right now."
    ),
    "Csak duckdns.org vagy myaddr.tools végű név adható meg.": (
        "Only names ending in duckdns.org or myaddr.tools can be used."
    ),
    "A név szolgáltatója most nem érhető el.": "The provider of the name is not available right now.",
    "A név szolgáltatója nem fogadta el a nevet vagy a kulcsot.": (
        "The provider of the name did not accept the name or the token."
    ),
    "A név szolgáltatójánál a változás nem jelent meg időben.": (
        "The change did not appear in time at the provider of the name."
    ),
    "A tanúsítvány kiállítója most nem érhető el.": "The certificate authority is not available right now.",
    "A tanúsítvány kiállítója most nem fogad több kérést, később újra megpróbálom.": (
        "The certificate authority does not accept more requests now, it will be tried again later."
    ),
    "A tanúsítvány kiállítója nem fogadta el a név igazolását.": (
        "The certificate authority did not accept the proof for the name."
    ),
    "A tanúsítvány kiállítója visszautasította a kérést ({status}).": (
        "The certificate authority refused the request ({status})."
    ),
    # Downloads
    "A szerver nem írhat a letöltések mappájába, ezért új letöltés nem indul el.": (
        "The server may not write into the folder of the downloads, so no new download will start."
    ),
    "A letöltések lemeze megtelt vagy nem érhető el, ezért új letöltés nem indul el.": (
        "The disk of the downloads is full or cannot be reached, so no new download will start."
    ),
    # TorBox
    "A TorBox nem fogadta el ezt a kulcsot.": "TorBox did not accept this key.",
    "A TorBox most nem érhető el, így a kulcs nem ellenőrizhető.": (
        "TorBox cannot be reached now, so the key cannot be checked."
    ),
    "Az ingyenes TorBox-csomaggal ez nem működik, előfizetés kell hozzá.": (
        "This does not work with the free plan of TorBox, it needs a subscription."
    ),
    "A TorBox most nem adja a videót.": "TorBox does not give the video now.",
    # Moving in from StremHU Source
    "Itt nincs StremHU Source adatbázis: {file}": "There is no StremHU Source database here: {file}",
    "A régi adatmappa nem írható. Dockerben a --user root kapcsolóval futtasd ezt a parancsot.": (
        "The old data folder cannot be written. In Docker, run this command with --user root."
    ),
    "A régi adatbázis nem olvasható: {error}": "The old database cannot be read: {error}",
    "Csak üres szerverre lehet átköltözni, ezen már van felhasználó.": (
        "Moving in needs an empty server, and this one already has a user."
    ),
    "Nem töröltem semmit.": "Nothing was deleted.",
}
