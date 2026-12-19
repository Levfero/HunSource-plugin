// The English texts of the pages, by the Hungarian ones in the code. A missing one is a type error where it is used,
// and `language.test.ts` finds the ones that are not needed any more.

export const ENGLISH = {
  // Everywhere
  Nyelv: "Language",
  Mentés: "Save",
  Mégse: "Cancel",
  Törlés: "Delete",
  Másolás: "Copy",
  Kimásolva: "Copied",
  Hozzáadás: "Add",
  Beállítás: "Set",
  Bekapcsolás: "Turn on",
  Kikapcsolás: "Turn off",
  "Elmentve.": "Saved.",
  "Betöltés…": "Loading…",
  Aktív: "Active",
  Név: "Name",
  Jelszó: "Password",
  Felhasználónév: "User name",
  "Új jelszó": "New password",
  "Legalább 8 karakter.": "At least 8 characters.",
  "Az új jelszó elmentve.": "The new password has been saved.",
  "Üresen nincs korlát.": "Leave it empty for no limit.",
  "A kiegészítő címe": "Address of the add-on",
  "API-kulcs": "API key",
  "az imént": "just now",
  "{item} előrébb": "Move {item} up",
  "{item} hátrébb": "Move {item} down",
  "{item} elvétele": "Remove {item}",
  "A szerver nem érhető el.": "The server cannot be reached.",
  "A szerver hibát jelzett.": "The server has reported an error.",
  "Valamelyik érték nem megfelelő.": "One of the values is not right.",

  // Menu
  Oldalak: "Pages",
  Kilépés: "Log out",
  Lejátszó: "Player",
  Streamlista: "Stream list",
  "Eszköz párosítása": "Pair a device",
  Fiókom: "My account",
  Lejátszások: "Playbacks",
  Trackerek: "Trackers",
  Torrentek: "Torrents",
  Felhasználók: "Users",
  Szerver: "Server",
  Napló: "Log",

  // Logging in
  "Üdv a HunSource-ban!": "Welcome to HunSource!",
  Bejelentkezés: "Log in",
  Belépés: "Log in",
  Létrehozás: "Create",
  "Hozd létre a rendszergazda fiókját. Ha már van felhasználód, az ő nevét add meg: a lejátszóba felvett kiegészítő ugyanúgy működik tovább.":
    "Create the account of the administrator. If you already have a user, enter its name: the add-on in your player will keep working.",

  // Player
  "Ezzel a címmel veszed fel a HunSource-ot a lejátszódba.":
    "Use this address to add HunSource to your player.",
  "A Nuvio beállításaiban, a kiegészítőknél illeszd be ezt a címet:":
    "In the settings of Nuvio, paste this address under add-ons:",
  "Ez a cím csak ezen a gépen működik. Más eszközhöz nyisd meg ezt az oldalt a szerver hálózati címén, és onnan másold ki.":
    "This address only works on this computer. For other devices, open this page at the network address of the server, and copy it from there.",
  "Ha ezen az eszközön van Stremio, egy kattintással felveheted.":
    "If Stremio is installed on this device, you can add it with one click.",
  "Megnyitás Stremióban": "Open in Stremio",
  "Ezek a programok is kereshetnek a trackereiden. Torznab-indexerként vedd fel, ezekkel az adatokkal:":
    "These programs can search your trackers too. Add it as a Torznab indexer, with these details:",
  "Torznab-cím": "Torznab address",
  "Új cím": "New address",
  "A cím a te kulcsodat tartalmazza, ezért bánj vele úgy, mint egy jelszóval. Ha illetéktelen kézbe került, kérj újat.":
    "The address contains your key, so treat it like a password. If somebody else has got hold of it, ask for a new one.",
  "Új cím kérése": "Get a new address",
  "A régi cím azonnal megszűnik, minden lejátszóban fel kell venned az újat.":
    "The old address stops working at once, and you have to add the new one in every player.",
  "Kész, fent már az új cím látszik.": "Done, the new address is shown above.",

  // Stream list
  "Mi legyen elöl a lejátszóban, és mit ne mutasson. A már letöltött és a legutóbb nézett torrent mindig az első.":
    "What comes first in the player, and what is hidden. Torrents that are downloaded or were watched last are always first.",
  Magyar: "Hungarian",
  Angol: "English",
  Japán: "Japanese",
  Koreai: "Korean",
  Német: "German",
  Francia: "French",
  Spanyol: "Spanish",
  Olasz: "Italian",
  "A hang nyelve": "Language of the sound",
  Felbontás: "Resolution",
  "Seederek száma": "Number of seeders",
  Sorrend: "Order",
  "Az első szempont dönt; a következő csak az egyformák között.":
    "The first one decides; the next one only matters between equals.",
  "A kedvenced legyen elöl. Ami nincs a listában, az is látszik, csak hátrébb.":
    "Put your favourite first. What is not in the list is still shown, only further down.",
  "A kedvenced legyen elöl. Amit elveszel, azt nem mutatja.":
    "Put your favourite first. What you remove is not shown.",
  "Ezeket ne mutassa": "Hide these",
  "HDR és Dolby Vision": "HDR and Dolby Vision",
  "Ha a tévéd nem tudja, fakó képet kapnál.":
    "If your TV does not support it, the picture would look washed out.",
  Forrás: "Source",
  Kódolás: "Encoding",
  "Ennél kevesebb seeder": "Fewer seeders than this",
  "Felbontásonként ennyi után a többi": "The rest after this many of each resolution",
  "Üresen mindet mutatja.": "Leave it empty to show all.",
  "Ennél nagyobb fájl (GiB)": "Files larger than this (GiB)",
  Feliratok: "Subtitles",
  "Magyar felirat másik torrentből, ha a nézettben nincs":
    "Hungarian subtitles from another torrent if the watched one has none",
  "Csúszhat a képhez képest, és azt a torrentet is seedelni kell.":
    "They may be out of sync, and that torrent has to be seeded too.",
  "Keresés a lejátszóból": "Search from the player",
  "A lejátszó keresője a trackereken is keressen": "The search of the player also searches the trackers",
  "Így az is megtalálható, amit a katalógusok nem ismernek. A kiegészítőt egyszer újra fel kell venni hozzá, ha ennél régebben adtad hozzá.":
    "This also finds what the catalogues do not know. If you added the add-on before this existed, add it again once.",
  "A találatok kinézete": "Look of the results",
  "Így néz ki egy-egy találat a lejátszóban. Az előnézet kitalált filmekkel készül.":
    "This is what a result looks like in the player. The preview uses made-up films.",
  Kinézet: "Look",
  Egyéni: "Custom",
  Előnézet: "Preview",
  "Sablon szerkesztése": "Edit the template",
  "Ezekhez itt nincs adat, ezért üresen maradnak: {names}":
    "Nothing is known about these here, so they stay empty: {names}",
  "A nyelve ugyanaz, mint az AIOStreams sablonjaié, ezért az ott mentett fájl is betölthető. A {group} rész csak akkor jelenik meg, ha minden adat megvan benne.":
    "Its language is that of the AIOStreams templates, so a file saved there can be loaded too. A {group} part only appears if every field in it has a value.",
  Leírás: "Description",
  "Betöltés fájlból": "Load from a file",
  "Mentés fájlba": "Save to a file",
  "Vissza az alapra": "Back to the standard one",
  "Beszúrható adatok": "Fields to insert",
  "Ez nem sablonfájl: nincs benne „name” és „description”.":
    "This is not a template file: it has no “name” and “description”.",
  "A lejátszó szövegeinek nyelve": "Language of the texts in the player",
  "Ezen a nyelven írja ki a lejátszóban például azt, hogy egy torrent már letöltődött.":
    "The player uses it to tell, for example, that a torrent has already been downloaded.",
  "Elmentve. A lista következő megnyitásától érvényes.":
    "Saved. It applies from the next time the list is opened.",

  // Pairing a device
  "Olyan lejátszóhoz, amely kódot mutat, például Kodihoz a tévén.":
    "For players that show a code, for example Kodi on a TV.",
  "1. A lejátszón": "1. In the player",
  "A StremHU Kodi-kiegészítőjében ezt a címet add meg:": "Enter this address in the Kodi add-on of StremHU:",
  "A szerver címe": "Address of the server",
  "2. Itt": "2. Here",
  "A lejátszó mutat egy négyjegyű kódot. Ha beírod, a te nevedben fogja használni a szervert.":
    "The player shows a code of four digits. Once you enter it, the player uses the server in your name.",
  Kód: "Code",
  "Kész, az eszköz be van jelentkezve.": "Done, the device is logged in.",
  Párosítás: "Pair",

  // My account
  Jelszócsere: "Change password",
  "Jelenlegi jelszó": "Current password",
  "Legalább 8 karakter. A többi böngészőben újra be kell lépned.":
    "At least 8 characters. You will have to log in again in your other browsers.",

  // Playbacks
  "Ki mit néz most, és mit nézett az elmúlt fél évben.":
    "Who is watching what now, and what they watched in the last half year.",
  Most: "Now",
  "Most senki nem néz semmit.": "Nobody is watching anything now.",
  "{user}, {when} kezdte": "{user}, started {when}",
  "Eddig ért a lejátszó": "Position of the player",
  Korábban: "Earlier",
  "Még nincs mit mutatni.": "There is nothing to show yet.",

  // Trackers
  "Ezeken keres a HunSource, a te fiókjaiddal. A jelszavak csak a szervereden tárolódnak.":
    "HunSource searches these, with your accounts. The passwords are only stored on your server.",
  "Fiók: {name}": "Account: {name}",
  "Nincs beállítva.": "Not set up.",
  "Ennek az oldalnak a belépésénél olyan ellenőrzés van, amelyet csak ember tud teljesíteni. Ezért te lépsz be, és a HunSource a böngésződ sütijét használja.":
    "The login of this site has a test that only a person can pass. So you log in, and HunSource uses the cookie of your browser.",
  "Ebben a böngészőben lépj be ide: {site}": "Log in here, in this browser: {site}",
  "Nyomd meg ott az F12-t, válaszd a Network (Hálózat) fület, és frissítsd az oldalt.":
    "Press F12 there, choose the Network tab, and reload the page.",
  "Kattints a lista legfelső sorára, és a Request Headers (Kérelemfejlécek) résznél másold ki a Cookie sor teljes értékét.":
    "Click the first row of the list, and copy the whole value of the Cookie line under Request Headers.",
  "Süti (Cookie)": "Cookie",
  "Ugyanolyan titok, mint a jelszó. Ha kilépsz az oldalról a böngészőben, ez is érvényét veszti.":
    "It is a secret like the password. If you log out of the site in the browser, it becomes invalid too.",
  "Fiók módosítása": "Change account",
  "Fiók megadása": "Add account",
  Eltávolítás: "Remove",
  "Többet nem keres itt: {name}. A letöltött torrentek megmaradnak és tovább seedelnek, de maguktól már nem törlődnek.":
    "It will not search here any more: {name}. The downloaded torrents stay and keep seeding, but they will not be deleted automatically.",
  "A kétlépcsős azonosítás titkos kulcsa": "Secret key of the two-factor login",
  "Csak akkor kell, ha be van kapcsolva. Nem a hatjegyű kód, hanem a bekapcsoláskor kapott hosszú kulcs.":
    "Only needed if it is turned on. Not the code of six digits, but the long key you got when you turned it on.",
  "Mindig a teljes torrentet töltse le": "Always download the whole torrent",
  "Kikapcsolva csak azt a részt tölti le, amelyet néztek. A meglévő torrentekre a következő megnyitásuktól érvényes.":
    "If it is off, only the part you are watching is downloaded. For existing torrents it applies from the next time they are opened.",
  "Ennek a trackernek a szabályzata a teljes letöltést kéri.":
    "The rules of this tracker require downloading the whole torrent.",
  "Belépés…": "Logging in…",
  "Belépés és mentés": "Log in and save",

  // Torrents
  "Amit megnéztetek, az itt marad és seedel. A szerver magától csak azt törli, amit a tracker szerint már nem kell seedelni.":
    "What you have watched stays here and keeps seeding. On its own, the server only deletes what the tracker does not require to be seeded any more.",
  "A lemezen": "On the disk",
  "Szabad hely": "Free space",
  Letöltés: "Download",
  Feltöltés: "Upload",
  "Még nincs letöltött torrent.": "There are no downloaded torrents yet.",
  "feltöltve {size}": "{size} uploaded",
  "{count} kapcsolat": "{count} connected",
  "most nézik": "being watched now",
  "nézve {when}": "watched {when}",
  Megtartom: "Keep it",
  "Kivétel az automatikus törlés alól.": "It is left out of the automatic deletion.",
  "Seedelni kell még: {time}.": "It still has to be seeded: {time}.",
  "A tracker szerint még seedelni kell.": "According to the tracker it still has to be seeded.",
  "Már nem kell seedelni.": "It does not have to be seeded any more.",
  "Még nem tudni, hogy meddig kell seedelni.": "It is not known yet how long it has to be seeded.",
  "Megtartod, ezért magától nem törlődik.": "You are keeping it, so it is not deleted automatically.",
  "Nincs kitűzve, hogy mikor törlődjön.": "No time is set for deleting it.",
  "Hamarosan törlődik.": "It will be deleted soon.",
  "Törlődik: {when}.": "It will be deleted {when}.",
  "Utána törlődik.": "It will be deleted after that.",
  "Utána törlődik, de legkorábban {when}.": "It will be deleted after that, {when} at the earliest.",
  Részletek: "Details",
  "Letöltve összesen": "Downloaded in total",
  "Feltöltve összesen": "Uploaded in total",
  Arány: "Ratio",
  "Ennyi ideje seedel": "Seeding for",
  Hozzáadva: "Added",
  Darabok: "Pieces",
  Seederek: "Seeders",
  Letöltők: "Downloaders",
  "{count} (összesen {all})": "{count} (of {all})",
  "Következő bejelentkezés": "Next announce in",
  "A tracker válaszol.": "The tracker answers.",
  "A tracker nem válaszol.": "The tracker does not answer.",
  "Még nem jelentkezett be.": "It has not announced itself yet.",
  "Azonosító: {hash}": "Identifier: {hash}",
  "Fájlok ({count})": "Files ({count})",
  Letöltve: "Downloaded",
  "Törlés…": "Deleting…",
  "Törlöd a lemezről? Ha újra megnéznéd, megint le kell tölteni.":
    "Delete it from the disk? To watch it again, it has to be downloaded again.",
  "Ha most törlöd, a tracker hit and runként számíthatja.":
    "If you delete it now, the tracker may count it as a hit and run.",
  "Törlés mégis": "Delete anyway",

  // Users
  "Mindenkinek saját címe, streamlistája és nézési előzménye van. A trackerfiókok közösek.":
    "Everybody has their own address, stream list and watch history. The tracker accounts are shared.",
  "{name} (te)": "{name} (you)",
  "Nincs jelszava: csak a lejátszót használhatja, ide nem léphet be.":
    "No password: this user can only use the player, and cannot log in here.",
  Rendszergazda: "Administrator",
  "A streamlistája beállításai": "Preferences of the stream list",
  "Törlöd ezt a felhasználót: {name}? A lejátszójában megszűnik a HunSource.":
    "Delete this user: {name}? HunSource will stop working in their player.",
  "Egyszerre legfeljebb ennyi lejátszás": "Most playbacks at the same time",
  "Új felhasználó": "New user",
  "Üresen hagyhatod, ha csak a lejátszót fogja használni.":
    "You can leave it empty for somebody who only uses the player.",
  "Kész, fent megtalálod a kiegészítője címét.": "Done, the address of the add-on is shown above.",

  // VPN
  "Csak a torrentforgalom megy át rajta. A lejátszás, a keresés és ez a felület a szokásos hálózaton marad.":
    "Only the torrent traffic goes through it. Playing, searching and these pages stay on the usual network.",
  Bekapcsolva: "On",
  Kikapcsolva: "Off",
  "A torrentek közvetlenül, a saját IP-címeddel forgalmaznak.":
    "The torrents connect directly, with your own IP address.",
  "A torrentforgalom a VPN-en megy. Kapcsolódott: {when}.":
    "The torrent traffic goes through the VPN. Connected: {when}.",
  "Kapcsolódás… Addig a torrentforgalom áll.": "Connecting… Until then the torrents are stopped.",
  "A futó torrentek is azonnal a saját IP-címeddel folytatják.":
    "The running torrents will continue with your own IP address at once.",
  "Ha a kapcsolat megszakad, a torrentek megállnak, és maguktól folytatódnak, amint újra él. Közvetlenül sosem forgalmaznak, amíg a VPN be van kapcsolva. Ami már letöltődött, közben is lejátszható.":
    "If the connection is lost, the torrents stop, and continue on their own once it is back. While the VPN is on, they never connect directly. What has already been downloaded can still be played.",
  Szerverek: "Servers",
  "Ha az egyik egy percig nem válaszol, automatikusan a következő jön.":
    "If one does not answer for a minute, the next one is used automatically.",
  "(ezt használja)": "(in use)",
  "Ezt használja": "Use this one",
  "Törlöd ezt a szervert: {name}?": "Delete this server: {name}?",
  "Új szerver": "New server",
  "A VPN-szolgáltatód oldalán tölts le egy WireGuard-konfigurációt ({extension}), lehetőleg olyan szerverhez, amely engedi a torrentezést. Ugyanazt a fájlt más eszközön ne használd.":
    "Download a WireGuard configuration ({extension}) from the site of your VPN provider, preferably for a server that allows torrents. Do not use the same file on another device.",
  Fájl: "File",
  "Vagy illeszd be a tartalmát": "Or paste what is in it",
  "Például: Budapest.": "For example: Budapest.",

  // Server
  Tárhely: "Storage",
  "Meddig maradjon meg, amit megnéztetek?": "How long should it keep what you have watched?",
  "Csak amíg seedelni kell": "Only as long as it has to be seeded",
  "Ha a tracker már nem kéri, törlődik. A nézés utáni egy napban még nem.":
    "It is deleted if the tracker does not require it any more, but not within a day after watching.",
  "Az utolsó nézés után még ennyi napig": "For this many days after it was last watched",
  "Tovább is, ha a tracker miatt még seedelni kell.": "Longer if the tracker still requires seeding.",
  "Napok száma": "Number of days",
  "Amíg kézzel nem törlöm": "Until I delete it myself",
  "Fölötte a legrégebben nézettek hamarabb törlődnek, ha már nem kell seedelni őket.":
    "Above it, the ones watched the longest ago are deleted sooner, if they do not have to be seeded any more.",
  "Amit a tracker szerint még seedelni kell, azt a szerver semmiképp nem törli. Egy friss letöltés késve is felkerülhet a tracker listájára, ezért amit ott még nem látott, azt három napig őrzi. Egy-egy torrentet a Torrentek oldalon tarthatsz meg.":
    "The server never deletes what still has to be seeded according to the tracker. A new download may show up late on the tracker's list, so what has not been there yet is kept for three days. You can keep single torrents on the Torrents page.",
  "Legfeljebb ennyi helyet foglaljon (GiB)": "Most space it may use (GiB)",
  "A napi törlés ideje": "Time of the daily cleanup",
  "Magától csak ekkor töröl. Ha éppen nem fut a szerver, a következő indulása után pótolja.":
    "This is the only time it deletes anything on its own. If the server is not running then, it makes up for it after it starts again.",
  Torrentforgalom: "Torrent traffic",
  "Üresen nincs korlát. A feltöltés erős korlátozásával tovább tart, mire a trackeren letelik a seedelés.":
    "Leave them empty for no limit. With a very low upload limit it takes longer until the tracker does not require seeding any more.",
  "Letöltés (Mbit/s)": "Download (Mbit/s)",
  "Feltöltés (Mbit/s)": "Upload (Mbit/s)",
  "Kapcsolatok száma": "Number of connections",
  "Ingyenes kulccsal több magyar sorozatot talál meg.": "With a free key it finds more Hungarian series.",
  "Itt kérhetsz egyet.": "You can get one here.",
  "Nincs bekapcsolva.": "Not turned on.",
  "Másik kulcs": "Another key",
  "A szerver elfelejti a kulcsot.": "The server will forget the key.",

  // HTTPS
  "Titkosított kapcsolat (HTTPS)": "Encrypted connection (HTTPS)",
  "Egyes lejátszók és böngészők csak így fogadják el a kiegészítőt. A mostani címed mellette ugyanúgy működik tovább.":
    "Some players and browsers only accept the add-on like this. Your current address keeps working as well.",
  "A tanúsítvány igénylése folyamatban. Ez néhány percig tart, addig elnavigálhatsz.":
    "The certificate has been requested. This takes a few minutes, and you can leave this page in the meantime.",
  "Bekapcsolás…": "Turning on…",
  "Bekapcsolás az otthoni hálózaton": "Turn on for the home network",
  "Nyisd meg ezt a címet, és a {page} oldalon onnan másold ki a kiegészítő címét:":
    "Open this address, and copy the address of the add-on from the {page} page there:",
  "A szerver ezen a néven érhető el. Nyisd meg, és a {page} oldalon onnan másold ki a kiegészítő címét:":
    "The server can be reached by this name. Open it, and copy the address of the add-on from the {page} page there:",
  "A címéhez nyisd meg ezt az oldalt a szerver helyi IP-címén, például: {address}":
    "To see its address, open this page at the local IP address of the server, for example: {address}",
  "A saját tanúsítványoddal működik, a {port}-es porton: azon a néven nyisd meg, amelyre kiállították.":
    "It works with your own certificate, on port {port}: open it by the name that the certificate was issued for.",
  "A https-sel kezdődő címek nem fognak működni. A lejátszókban, ahol ilyet adtál meg, újra fel kell venned a kiegészítőt.":
    "Addresses starting with https will stop working. Where you have added one to a player, you have to add the add-on again.",
  "Az otthoni hálózathoz egy ingyenes, nyilvános tanúsítványt használ (local-ip.medicmobile.org). Ez a kompatibilitáshoz kell, a kulcsát bárki ismerheti, ezért az internet felé ne ezt használd.":
    "On the home network it uses a free, public certificate (local-ip.medicmobile.org). It is there for compatibility, and anybody can know its key, so do not use it towards the internet.",
  "Saját név, ingyen": "A name of your own, for free",
  "Regisztrálj egy nevet a {duckdns} vagy a {myaddr} oldalán. A szerver tanúsítványt kér hozzá a Let's Encrypttől, és magától megújítja.":
    "Register a name at {duckdns} or {myaddr}. The server gets a certificate for it from Let's Encrypt, and renews it automatically.",
  "Kulcs (token)": "Key (token)",
  "A név szolgáltatójától kapod.": "You get it from the provider of the name.",
  "Csak az otthoni hálózaton használom": "I only use it on the home network",
  "A szerver helyi IP-címe": "Local IP address of the server",
  "A routerben rögzítsd, hogy ne változzon.": "Fix it in the router so that it does not change.",
  "A név az internetes címedet követi. A routeren a 7443-as portot a szerverhez kell irányítanod. Így a bejelentkező oldalt bárki elérheti, ezért használj erős jelszót.":
    "The name follows your address on the internet. You have to forward port 7443 to the server in your router. Then anybody can reach the login page, so use a strong password.",
  "A bekapcsolással elfogadod a {terms}. A név bekerül a tanúsítványok nyilvános jegyzékébe.":
    "By turning it on you accept the {terms}. The name will be listed in the public register of certificates.",
  "Let's Encrypt feltételeit": "terms of Let's Encrypt",
  "Név használata": "Use this name",
  "Saját tanúsítvány": "A certificate of your own",
  "Tanúsítvány a teljes lánccal (fullchain.pem)": "Certificate with the whole chain (fullchain.pem)",
  "Kulcs (privkey.pem)": "Key (privkey.pem)",
  "Elmentve, már ezt használja.": "Saved, and already in use.",
  "Mentés és bekapcsolás": "Save and turn on",

  // Log
  "Az indítás óta történtek, a legfrissebb elöl. Jelszó és kulcs nem kerül bele.":
    "What has happened since the start, the latest first, in Hungarian. It contains no passwords or keys.",
  "Csak a hibák és figyelmeztetések": "Only errors and warnings",
  "Nincs ilyen bejegyzés.": "There are no such entries.",
};
