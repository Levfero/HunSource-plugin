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
  "nincs korlát": "no limit",
  "Üresen nincs korlát.": "No limit if empty.",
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
  "Megvan a TorBoxon": "TorBox has it",
  "Ami megvan a TorBoxon, az azonnal indul, ezért a seederek számánál is az élre kerül. Ez csak akkor számít, ha a szerverhez van megadva TorBox-kulcs.":
    "What TorBox has starts at once, so it also comes first by the number of seeders. This only matters if the server has a key for TorBox.",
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
  "Ennél nagyobb fájl (GiB)": "Files larger than this (GiB)",
  Feliratok: "Subtitles",
  "Magyar felirat másik torrentből, ha a nézettben nincs":
    "Hungarian subtitles from another torrent if the watched one has none",
  "Csúszhat a képhez képest, és azt a torrentet is seedelni kell.":
    "They may be out of sync, and that torrent has to be seeded too.",
  Előtöltés: "Preloading",
  "Következő epizód előtöltése": "Preload next episode",
  "Ha egy sorozatrész letöltődött, ugyanabból a csomagból előre letölti a következő rész elejét és feliratát.":
    "Once an episode is on disk, downloads the start and subtitles of the next one from the same pack.",
  "Hogyan működik az előtöltés?": "How does preloading work?",
  "Sorozatnézés közben, amint az éppen nézett rész teljesen megérkezett a lemezre, a szerver a háttérben előre letölti ugyanabból az évadcsomagból a következő rész elejét, végét és magyar feliratát.":
    "While watching a series, once the current episode is completely on disk, the server preloads the start, end, and Hungarian subtitles of the next episode from the same season pack in the background.",
  "Így a következő rész azonnal, pufferelés nélkül indul. Másik torrentet sosem nyit meg hozzá.":
    "This lets the next episode start immediately without buffering. It never opens another torrent for this.",
  "Mire jó a keresés a lejátszóból?": "What is searching from the player for?",
  "Ha a lejátszó keresőjébe beírsz egy címet, a HunSource közvetlenül a beállított trackereiden is rákeres — így az is előkerül, amit a külső katalógusok nem ismernek (például magyar műsorok vagy ritkább csomagok).":
    "When you type a title into your player's search bar, HunSource searches your configured trackers directly — finding titles that external catalogues do not know (such as local shows or rare packs).",
  "Korhatáros felhasználónál biztonsági okból nem működik, mert egy torrent nevéből nem derül ki a korhatár.":
    "For accounts with an age limit this is disabled for safety, because a torrent's name does not reveal its age rating.",
  "Hogyan működik a Letöltve sáv?": "How does the Downloaded row work?",
  "Két saját sávot tesz a Stremio és a Nuvio kezdőképernyőjére (filmekhez és sorozatokhoz), amelyben minden, a szerveren már letöltött vagy megkezdett tartalom megjelenik.":
    "Adds two rows to the home screen of Stremio and Nuvio (for movies and series) showing every title already downloaded or started on the server.",
  "Így a többi felhasználó is rögtön látja, mi van már lent a lemezen — ezeket azonnal, tárhelykeret nélkül is meg tudják nézni. Korhatáros fióknál biztonsági okból üres marad.":
    "Other users can see at a glance what is already on disk and play it right away without using their storage limit. For age-limited accounts it stays empty for safety.",
  "Hogyan néz ki a tárhely kijelzése?": "What does the storage indicator look like?",
  "A forráslista alján egy összefoglaló kártya mutatja az engedélyezett trackereid állapotát (zöld, ha működik; piros, ha hibás) és a rendelkezésre álló helyet.":
    "A summary card at the bottom of the stream list shows the status of your allowed trackers (green when working, red on error) and the available space.",
  "Korlát nélkül": "Without a limit",
  "▓░░░░░░░░░ 14% · 📦 72.7 GiB / 496.2 GiB · 🟢 423.5 GiB szabad":
    "▓░░░░░░░░░ 14% · 📦 72.7 GiB / 496.2 GiB · 🟢 423.5 GiB free",
  Tárhelykerettel: "With a storage limit",
  "▓▓▓▓░░░░░░ 36% · 📦 18.4 GiB / 50.0 GiB · 🟢 31.6 GiB szabad":
    "▓▓▓▓░░░░░░ 36% · 📦 18.4 GiB / 50.0 GiB · 🟢 31.6 GiB free",
  "Mire jó a lejátszási korlát?": "What is the stream limit for?",
  "Korlátozza, hogy a felhasználó egyszerre hány külön filmet vagy epizódot tud elindítani. Ugyanannak a fájlnak a tekerése vagy újrapufferelése nem számít külön lejátszásnak.":
    "Limits how many separate movies or episodes the user can play at the same time. Seeking or re-buffering the same file does not count as another stream.",
  "Hogyan számolódik a tárhelykeret?": "How is the storage limit counted?",
  "Ha a felhasználó új letöltést indít, annak mérete hozzáadódik a foglalt tárhelyéhez: teljes letöltésű trackernél az egész torrent, egyébként csak a lemezre került rész.":
    "When the user starts a new download, its size counts toward their usage: the entire torrent on whole-download trackers, or only what has been written to disk otherwise.",
  "Ami már le van töltve a szerveren, azt keret nélkül is elindíthatja. Ha a napi vagy kézi takarítás töröl egy torrentet, a felszabaduló hely azonnal visszakerül a keretébe.":
    "Files already on the server can still be played without using any quota. When daily or manual cleanup deletes a torrent, the freed space immediately returns to their limit.",
  "Mire jó a tracker-korlátozás?": "What is tracker access control for?",
  "Alapból minden felhasználó az összes beállított trackerről kap találatokat. Ha kikapcsolod, kiválaszthatod, mely trackerekről kereshet és indíthat lejátszást.":
    "By default every user gets results from all configured trackers. Turn it off to choose which trackers they may search and stream from.",
  "Hasznos például, ha egy családtagnak csak a részleges letöltést támogató trackereket engeded, a szigorúbb vagy teljes letöltést kérő oldalakat pedig elrejted előle.":
    "Useful, for example, if you only want a family member to use trackers that allow partial downloads while hiding stricter or whole-download sites.",
  "Keresés a lejátszóból": "Search from the player",
  "A lejátszó keresője a trackereken is keressen": "The search of the player also searches the trackers",
  "Így az is megtalálható, amit a katalógusok nem ismernek. A kiegészítőt egyszer újra fel kell venni hozzá, ha ennél régebben adtad hozzá.":
    "This also finds what the catalogues do not know. If you added the add-on before this existed, add it again once.",
  "Letöltött tartalmak": "Downloaded content",
  "A letöltött és megkezdett tartalmak jelenjenek meg külön sávban":
    "Show downloaded and started titles in a separate row",
  "A szerveren lévő filmek és sorozatok megjelennek a lejátszóban (HunSource – Letöltve). A kiegészítőt egyszer újra fel kell venni hozzá.":
    "Movies and series already on the server appear in the player (HunSource – Downloaded). Add the add-on again once to see it.",
  "Tárhely kijelzése a forráslistában": "Show storage in the stream list",
  "A találatok alján mutatja, mennyi tárhely telt meg, és mennyi szabad (vagy mennyi maradt a keretedből).":
    "Shows at the bottom of the results how full the storage is, and how much is free (or left of your limit).",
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
  "Most senki nem néz semmit.": "Nobody is watching anything now.",
  "{user}, {when} kezdte": "{user}, started {when}",
  "Eddig ért a lejátszó": "Position of the player",
  "Még nincs mit mutatni.": "There is nothing to show yet.",
  "fájl, torrent vagy felhasználó": "file, torrent or user",
  Felhasználó: "User",
  Időszak: "Time period",
  "Utolsó 24 óra": "Last 24 hours",
  "Utolsó 7 nap": "Last 7 days",
  "Utolsó 30 nap": "Last 30 days",

  // Trackers
  "Ezeken keres a HunSource, a te fiókjaiddal. A jelszavak csak a szervereden tárolódnak.":
    "HunSource searches these, with your accounts. The passwords are only stored on your server.",
  "Fiók: {name}": "Account: {name}",
  "Ennek az oldalnak a belépésénél olyan ellenőrzés van, amelyet csak ember tud teljesíteni. Ezért te lépsz be, és a HunSource a böngésződ sütijét használja.":
    "The login of this site has a test that only a person can pass. So you log in, and HunSource uses the cookie of your browser.",
  "Tartaléknak a böngészőm sütijét is megadom": "Also give the cookie of my browser, as a fallback",
  "Ha a tracker a jó jelszót sem fogadja el, a HunSource ezzel lép be.":
    "If the tracker refuses even the right password, HunSource logs in with this.",
  "Ebben a böngészőben lépj be ide: {site}": "Log in here, in this browser: {site}",
  "Nyomd meg ott az F12-t, válaszd a Network (Hálózat) fület, és frissítsd az oldalt.":
    "Press F12 there, choose the Network tab, and reload the page.",
  "Kattints a lista legfelső sorára, és a Request Headers (Kérelemfejlécek) résznél másold ki a Cookie sor teljes értékét.":
    "Click the first row of the list, and copy the whole value of the Cookie line under Request Headers.",
  "Süti (Cookie)": "Cookie",
  "Ugyanolyan titok, mint a jelszó. Ha kilépsz az oldalról a böngészőben, ez is érvényét veszti.":
    "It is a secret like the password. If you log out of the site in the browser, it becomes invalid too.",
  "Fiók módosítása": "Change account",
  "Új tracker": "New tracker",
  "Melyik trackeren van fiókod?": "Which tracker do you have an account on?",
  "Válassz a listából…": "Choose from the list…",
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
  "Seedelni kell: {time}": "Has to be seeded: {time}",
  "törlés {when}": "deleted {when}",
  "utána törlődik": "deleted after that",
  "hamarosan törlődik": "deleted soon",
  Áttekintés: "Overview",
  Fájlok: "Files",
  Részletek: "Details",
  "Utoljára nézve": "Last watched",
  Feltöltve: "Uploaded",
  Forgalom: "Traffic",
  "Kézzel törölhető": "Can be deleted by hand",
  "Letöltve: {percent}": "Downloaded: {percent}",
  "Letöltés alatt": "Downloading",
  "Részben letöltve": "Downloaded in part",
  Visszatöltve: "Uploaded back",
  "törlés legkorábban {when}": "deleted {when} at the earliest",
  "visszatöltve {percent}": "{percent} uploaded back",
  "{count} torrent": "{count} torrents",
  "Magától törlődik": "Deletes itself",
  "Eddig kell seedelni": "To be seeded until",
  "Legkorábbi törlés": "Deleted at the earliest",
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
  "Utoljára aktív: {when}": "Last active: {when}",
  "Nincs aktivitás": "No activity",
  "Nincs jelszava: csak a lejátszót használhatja, ide nem léphet be.":
    "No password: this user can only use the player, and cannot log in here.",
  Rendszergazda: "Administrator",
  "A streamlistája beállításai": "Preferences of the stream list",
  "Törlöd ezt a felhasználót: {name}? A lejátszójában megszűnik a HunSource.":
    "Delete this user: {name}? HunSource will stop working in their player.",
  "Egyszerre legfeljebb ennyi lejátszás": "Most playbacks at the same time",
  "Foglalt tárhely": "Used storage",
  "Foglalt tárhely: {used}": "Used storage: {used}",
  "Foglalt tárhely: {used} / {limit} GiB ({percent})": "Used storage: {used} / {limit} GiB ({percent})",
  "Tárhelykeret (GiB)": "Storage limit (GiB)",
  "Üresen nincs korlát. Teljes letöltésű trackernél az egész torrent, egyébként a letöltött rész számít bele.":
    "No limit if empty. Whole-download trackers count the entire torrent; otherwise what has been downloaded counts.",
  "Engedélyezett trackerek": "Allowed trackers",
  "Mit kap a felhasználó a TorBoxról?": "What does the user get from TorBox?",
  "Bekapcsolva azt is megkapja, ami csak a neki nem engedélyezett trackereken van fent, de csak akkor, ha a TorBoxon már megvan. Ezeket a szerver onnan játssza le: letöltés és seedelés nem indul miattuk.":
    "When turned on, they also get what is only on the trackers not allowed for them, but only if TorBox already has it. The server plays these from there: they start no download and no seeding.",
  "Ha egyetlen trackert sem engedélyezel neki, akkor csak a TorBoxon meglévő videókat látja, és semmit sem tölthet le.":
    "If you allow no tracker at all, they only see the videos that TorBox has, and cannot download anything.",
  "Használhatja a TorBoxot": "May use TorBox",
  "Kikapcsolva minden a neki engedélyezett trackerekről indul.":
    "When turned off, everything starts from the trackers allowed for them.",
  "Most csak azt kapja, ami a TorBoxon megvan. Letöltést nem indíthat.":
    "Now they only get what TorBox has. They cannot start a download.",
  "Minden beállított tracker": "All configured trackers",
  "Kikapcsolva megadhatod, mely trackerekről kereshet és tölthet le.":
    "When turned off, you can choose which trackers this user may search and download from.",
  "Nincs beállított tracker.": "No tracker is set up.",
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
  "Ha a tracker már nem kéri, a következő takarításkor törlődik.":
    "Deleted on the next cleanup once the tracker no longer requires it.",
  "Az utolsó nézés után még ennyi napig": "For this many days after it was last watched",
  "Tovább is, ha a tracker miatt még seedelni kell.": "Longer if the tracker still requires seeding.",
  "Napok száma": "Number of days",
  "Amíg kézzel nem törlöm": "Until I delete it myself",
  "Fölötte a legrégebben nézettek hamarabb törlődnek, ha már nem kell seedelni őket.":
    "Above it, the ones watched the longest ago are deleted sooner, if they do not have to be seeded any more.",
  "Legfeljebb ennyi helyet foglaljon (GiB)": "Most space it may use (GiB)",
  "A napi törlés ideje": "Time of the daily cleanup",
  "Magától csak ekkor töröl. Ha éppen nem fut a szerver, a következő indulása után pótolja.":
    "This is the only time it deletes anything on its own. If the server is not running then, it makes up for it after it starts again.",
  "Takarítás most": "Clean up now",
  "Takarítás…": "Cleaning up…",
  "Nem volt törölhető torrent.": "There was nothing that could be deleted.",
  "Törölve: {count} torrent.": "Deleted: {count} torrents.",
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
  "Csak a hibák és figyelmeztetések": "Only errors and warnings",
  "Nincs ilyen bejegyzés.": "There are no such entries.",
  Alap: "Basics",
  Média: "Media",
  Rendszer: "System",
  "Segítség: {about}": "Help: {about}",
  "Mentetlen módosítások": "Unsaved changes",
  "Most megy": "Playing now",
  Legutóbb: "Recently",
  "Indíts el valamit a lejátszóban, és itt követheted, hol tart.":
    "Start something in the player, and you can follow here where it is.",
  "Hogyan áll össze a sorrend?": "How is the order decided?",
  "A lista elején mindig az van, amit már letöltöttél, utána az, amit legutóbb néztél. A többit ezek a szempontok rendezik, fentről lefelé.":
    "What you have already downloaded always comes first, then what you watched last. The rest is ordered by these, from top to bottom.",
  "Például ha a hang nyelve az első, egy magyar 720p megelőzi az angol 4K-t. Ha a felbontást teszed előre, akkor fordítva. Új szempontot a lista alatti gombokkal vehetsz fel.":
    "For example, if the language of the sound comes first, a Hungarian 720p is ahead of an English 4K. If you put the resolution first, it is the other way round. The buttons under the list add more criteria.",
  "Amihez nincs seeder, az a többi mögé kerül, mert azt most nem lehet letölteni.":
    "What has no seeders goes behind the rest, because it cannot be downloaded now.",
  "Honnan tudja a szerver a nyelvet?": "How does the server know the language?",
  "Az nCore-nál a torrent adatlapjáról, máshol a nevéből és a kategóriájából. A név néha hiányos, ezért a nyelv is lehet téves.":
    "On nCore from the details page of the torrent, elsewhere from its name and category. Names are sometimes incomplete, so the language can be wrong too.",
  "Ez a beállítás semmit nem rejt el, csak a sorrendet változtatja.":
    "This setting does not hide anything, it only changes the order.",
  "Mit érdemes elrejteni?": "What is worth hiding?",
  "A Remux a lemez tömörítés nélküli másolata: a legszebb kép, de egy film 50-80 GB is lehet. A CAM moziban, kamerával készült.":
    "A Remux is a copy of the disc without any compression: the best picture, but a film can be 50-80 GB. A CAM was made with a camera in a cinema.",
  "Az AV1 és az x265 kisebb fájlt ad, de régebbi tévék nem tudják lejátszani. Ha akadozik vagy fekete a kép, próbáld meg elrejteni őket.":
    "AV1 and x265 make smaller files, but older TVs cannot play them. If the picture stutters or stays black, try hiding these.",
  "Mikor segít a másik torrent?": "When does another torrent help?",
  "Ha a nézett torrentben nincs külön magyar feliratfájl, a lejátszó feliratmenüjében megjelenik egy másik torrenté is.":
    "If the torrent you watch has no separate Hungarian subtitle file, that of another torrent appears in the subtitle menu of the player.",
  "Csak akkor tölti le, amikor kiválasztod. Mivel egy másik változathoz készült, elcsúszhat a képhez képest, és azt a torrentet is seedelni kell.":
    "It is only downloaded when you choose it. It was made for another version, so it may be out of sync, and that torrent has to be seeded too.",
  "Hogyan működik a sablon?": "How does the template work?",
  "A kapcsos zárójelek helyére a találat adatai kerülnek, minden más úgy marad, ahogy leírtad. Például:":
    "The data of the result replaces what is in braces, everything else stays as you write it. For example:",
  "A felbontás, például 2160p.": "The resolution, e.g. 2160p.",
  "Ez a rész a pöttyel együtt eltűnik, ha nem ismert a kódolás.":
    "This part disappears together with the dot if the codec is not known.",
  "Egy villám, de csak akkor, ha már letöltődött.":
    "A lightning bolt, but only if it has already been downloaded.",
  "A „Beszúrható adatok” között mindet megtalálod. Elrontani nem tudod: hibás sablont nem lehet elmenteni, és az alapra bármikor visszatérhetsz.":
    "You find all of them under “Fields to insert”. You cannot break it: a wrong template cannot be saved, and you can go back to the standard one at any time.",
  "Mikor töröl a szerver?": "When does the server delete?",
  "Naponta egyszer, a beállított órában megkérdezi a trackereket, hogy mit kell még seedelni. Amit kell, azt semmiképp nem törli, és ha egy tracker nem válaszol, onnan semmit nem töröl.":
    "Once a day, at the chosen hour, it asks the trackers what still has to be seeded. That is never deleted, and if a tracker does not answer, nothing from there is.",
  "Egy friss letöltés késve is felkerülhet a tracker listájára. Ezért amit ott még nem látott, azt három napig akkor is megtartja, ha minden más szerint mehetne.":
    "A new download may show up late on the list of the tracker. So what has not been there yet is kept for three days, even if it could go otherwise.",
  "Ha egy torrentet végleg meg akarsz tartani, jelöld be nála a Torrentek oldalon, hogy „Megtartom”.":
    "To keep a torrent for good, tick “Keep it” on the Torrents page.",
  "Amit a tracker szerint még seedelni kell, azt a szerver semmiképp nem törli.":
    "The server never deletes what still has to be seeded according to the tracker.",
  "Mekkora korlátot adj meg?": "What limit should you set?",
  "Ha feltöltés közben lassú a többi eszközöd internete, a feltöltésnek add meg a csomagod feltöltési sebességének nagyjából 80 százalékát.":
    "If the internet is slow on your other devices while uploading, set the upload to about 80 percent of the upload speed you pay for.",
  "A szolgáltatók Mbit/s-ban adják meg a sebességet, itt is ez kell. 8 Mbit/s nagyjából 1 MB másodpercenként.":
    "Providers give the speed in Mbit/s, and so do you here. 8 Mbit/s is about 1 MB per second.",
  "Ha a routered sok kapcsolattól lefagy vagy belassul, vidd lejjebb a kapcsolatok számát, például 100-ra.":
    "If many connections freeze or slow down your router, lower the number of connections, for example to 100.",
  "Melyiket válaszd?": "Which one should you choose?",
  "Ha csak otthon nézel filmet, a „Bekapcsolás az otthoni hálózaton” elég: egy kattintás, és nem kell hozzá semmit regisztrálni.":
    "If you only watch at home, “Turn on for the home network” is enough: one click, and nothing to register.",
  "Ha az otthonodon kívülről is el akarod érni a szervert, kérj ingyen saját nevet. A tanúsítványt a szerver intézi hozzá, de a routeredben a portot neked kell megnyitnod.":
    "If you want to reach the server from outside too, get a free name of your own. The server takes care of its certificate, but you have to open the port in your router.",
  "Saját tanúsítványt akkor adj meg, ha már van egy a saját nevedhez.":
    "Only use your own certificate if you already have one for your own name.",
  "Mit csinál a VPN?": "What does the VPN do?",
  "A torrentek forgalmát egy másik szerveren vezeti át, így a többi letöltő annak a címét látja, nem a tiédet.":
    "It leads the traffic of the torrents through another server, so the other downloaders see the address of that, not yours.",
  "Mások ilyenkor nem tudnak hozzád kapcsolódni, ezért lassabb lehet a feltöltés. Egyes trackerek szabályzata korlátozza a VPN-t, ezért előbb nézd meg.":
    "Others cannot connect to you in the meantime, so uploading may be slower. The rules of some trackers restrict VPNs, so look at them first.",
  "Melyik címet add meg?": "Which address should you enter?",
  "A lejátszó azon a címen éri el a szervert, amelyiken most megnyitottad ezt az oldalt. Nyisd meg tehát úgy, ahogy a lejátszód is el fogja érni.":
    "The player reaches the server at the address where you have opened this page. So open it the way your player will reach it.",
  "A localhost csak ezen a gépen működik, a 192.168-cal kezdődő az otthoni hálózaton. Ha a lejátszód ragaszkodik a https-hez, azt a Szerver oldalon kapcsolhatod be.":
    "localhost only works on this computer, one that starts with 192.168 on the home network. If your player insists on https, you can turn it on on the Server page.",
  "Mikor kell a teljes torrent?": "When do you need the whole torrent?",
  "Nézés közben a szerver csak azt tölti le, amit nézel. Egy évadból így csak az a rész jön le, amelyiket elindítottad.":
    "While you watch, the server only downloads what you are watching. Of a season, only the episode you have started.",
  "Kapcsold be a teljes letöltést, ha a tracker szabályzata ezt kéri, vagy ha az arányodat szeretnéd javítani: aki mindent letöltött, az többet tud feltölteni.":
    "Turn on downloading everything if the rules of the tracker ask for it, or to improve your ratio: whoever has everything can upload more.",
  "Biztonsági mentés": "Backup",
  "Mi van a mentésben?": "What is in the backup?",
  "Minden, amit nem lehet újra letölteni: a felhasználók, a beállítások, a trackerek fiókjai, az előzmények és a lejátszó címei. A letöltött filmek nincsenek benne.":
    "Everything that cannot be downloaded again: the users, the settings, the accounts of the trackers, the history and the addresses of the player. The downloaded films are not in it.",
  "A szerver naponta készít egyet, és frissítés előtt is. Az utolsó hét napét tartja meg. Néha tölts le egyet más gépre is, mert a lemez hibája a mentéseket is elviheti.":
    "The server makes one every day, and before an update as well. It keeps those of the last seven days. Download one to another computer now and then, because a broken disk can take the backups with it.",
  "Visszaállítani a README leírása szerint lehet, leállított szerverrel.":
    "The README tells how to put one back, with the server stopped.",
  "A jelszavaid is benne vannak, ezért ne oszd meg senkivel.":
    "It contains your passwords too, so do not share it with anybody.",
  "Még nincs mentés. Az első indulás után öt perccel készül el.":
    "There is no backup yet. The first one is made five minutes after the start.",
  "Mentés most": "Back up now",
  "Mentés…": "Saving…",
  "Elkészült.": "Done.",
  "Hang formátuma": "Sound format",
  "Sima (SDR)": "Ordinary (SDR)",
  "Sima képernyőn kettőzött vagy összenyomott a képe.":
    "On an ordinary screen its picture is doubled or squeezed.",
  "Teljes letöltés": "Download everything",
  "Az egészet letölti, nem csak azt, amit néztek. Így többet tudsz visszatölteni.":
    "Downloads all of it, not only what you watch. This way you can upload more.",
  "A hit and run figyelése ki van kapcsolva ennél a trackernél.":
    "Hit and run is not watched on this tracker.",
  "A szerver azt is törölheti, amit ennél a trackernél még seedelned kellene.":
    "The server may also delete what you would still have to seed on this tracker.",
  "Törlés előtt a szerver megnézi a tracker listáján, hogy mit kell még seedelned, és azt megtartja.":
    "Before deleting, the server looks at the list of the tracker for what you still have to seed, and keeps that.",
  "Figyelés kikapcsolása": "Stop watching it",
  "Figyelés bekapcsolása": "Watch it again",
  "Ezután azt is törölheti, amit még seedelned kellene. Ezért a tracker büntetést adhat, akár a fiókodat is letilthatja. Biztosan kikapcsolod?":
    "After this it may also delete what you would still have to seed. The tracker may punish you for that, and even disable your account. Are you sure?",
  "Kapcsolódás a többi letöltőhöz": "Connecting to the other downloaders",
  "Alapból a legtöbb hálózaton ez a leggyorsabb. Csak akkor állítsd át, ha tudod, miért kell.":
    "The defaults are the fastest on most networks. Only change them if you know why.",
  Port: "Port",
  "Üresen az indításkor megadott, általában a 6881. Dockerben a compose.yaml fájlban is át kell írni.":
    "If empty, the one given at the start, usually 6881. In Docker it has to be changed in compose.yaml too.",
  "Port megnyitása a routeren (UPnP)": "Open the port on the router (UPnP)",
  "Megkéri a routert, hogy engedje be a letöltőket. Dockerben általában nem működik.":
    "Asks the router to let downloaders in. It usually does not work in Docker.",
  Titkosítás: "Encryption",
  "Engedélyezve (ajánlott)": "Allowed (recommended)",
  "Kötelező, kevesebb kapcsolattal": "Required, with fewer connections",
  "Tartalék, ha TCP-n nem jön adat, és mások így is kapcsolódhatnak hozzád. Kikapcsolva csak TCP-t használ.":
    "A fallback for when TCP brings no data, and others can connect to you this way too. Without it only TCP is used.",
  "Bekapcsolt VPN mellett a port, a UPnP és az uTP nem számít: minden az alagúton megy át.":
    "While the VPN is on, the port, UPnP and uTP do not count: everything goes through the tunnel.",
  "Mások ezt a címet látják": "Others see this address",
  "A saját címed": "Your own address",
  Válaszidő: "Response time",
  "A két cím egyforma, a VPN nem rejti el a tiédet.":
    "The two addresses are the same, the VPN does not hide yours.",
  "Működik: a VPN elrejti a saját címedet.": "It works: the VPN hides your own address.",
  "Ellenőrzés…": "Checking…",
  "VPN ellenőrzése": "Check the VPN",
  Újraindítás: "Restart",
  "A beállítások enélkül is életbe lépnek. Akkor lehet rá szükség, ha valami elakadt.":
    "Settings take effect without it. It may help if something is stuck.",
  "Újraindul, az oldal magától visszatér…": "It is restarting, the page comes back on its own…",
  "Szerver újraindítása": "Restart the server",
  "A futó lejátszások pár másodpercre megszakadnak. Újraindítod?":
    "Running playbacks stop for a few seconds. Restart it?",
  "Alapból a seederek száma az első, mert ami sokaknál megvan, az indul a leggyorsabban és akad a legkevésbé. Két torrentnek ritkán van ugyanannyi seedere, ezért a mögötte álló szempontok alig számítanak. Ha neked a nyelv vagy a felbontás fontosabb, tedd elé.":
    "By default the number of seeders comes first, because what many people have starts the fastest and stutters the least. Two torrents rarely have the same number of seeders, so whatever stands behind it hardly matters. If the language or the resolution is more important to you, put it first.",
  "Felbontásonként csak a legjobbak": "Only the best of each resolution",
  "Minden felbontásból csak az első néhány találat marad, a fenti sorrend szerint.":
    "Only the first few results of each resolution stay, in the order above.",
  "Ennyi maradjon felbontásonként": "How many of each resolution",
  Korhatár: "Age limit",
  "Csak olyan filmet és sorozatot ad, amely ennyi idős nézőnek is való. Amiről ez nem tudható, azt sem.":
    "Only gives movies and series that are meant for this age too. If that is not known, it does not give them either.",
  "Mit tud a korhatár?": "What does the age limit do?",
  "A magyar besorolást veszi a TMDb-ről. Ha az nincs, akkor a németet, a hollandot, a franciát, a britet vagy az amerikait, ebben a sorrendben.":
    "It takes the Hungarian rating from TMDb. Without one, the German, Dutch, French, British or American, in this order.",
  "A lejátszó a korhatáros filmek adatlapját is megmutathatja, de lejátszható találatot nem kap hozzájuk. A trackereken név szerint keresni ilyenkor nem lehet, mert egy torrent nevéből nem derül ki, kinek való.":
    "The player may still show the page of other movies, but gets nothing to play for them. Searching the trackers by name is not possible with a limit, because the name of a torrent does not tell who it is for.",
  "A felhasználó ezt nem tudja átállítani. Amit korábban már elindított, azt a lejátszója a megjegyzett linkkel még folytathatja.":
    "The user cannot change this. What they have already started, their player can still continue with the link it remembers.",
  "{age} év": "{age} years",
  "Nincs korlát": "No limit",
  Mindegyik: "All of them",
  "Éppen forgalmaz": "Active now",
  "Még seedelni kell": "Still has to be seeded",
  "Még nem tudni": "Not known yet",
  "Utoljára nézett": "Last watched",
  Méret: "Size",
  Feltöltött: "Uploaded",
  "Törlés ideje": "Time of deletion",
  Keresés: "Search",
  "név, tracker vagy felhasználó": "name, tracker or user",
  "Melyek látszanak": "Which ones to show",
  "{count} találat": "{count} results",
  "Továbbiak ({count})": "More ({count})",
  Kapcsolatok: "Connections",
  "Megnyitás a trackeren": "Open on the tracker",
  "Minden, amit a szerver a konténer naplójába ír, a legfrissebb elöl. Az újraindítás előtti sorok is megmaradnak.":
    "Everything that the server writes to the log of the container, the newest first. The lines from before a restart are kept too.",
  "Keresés a naplóban": "Search in the log",
  "Teljes napló letöltése": "Download the whole log",
  Régebbiek: "Older ones",
  "Jelszó, süti, kulcs és teljes webcím nem kerül bele. Filmek és sorozatok címe viszont igen: nézd át, mielőtt megosztod.":
    "Passwords, cookies, keys and full web addresses are not in it. Titles of movies and series are: look through it before sharing it.",
  "Tipp: katalógus a HunSource mellé": "Tip: a catalogue next to HunSource",
  "Miért kell katalógus?": "Why is a catalogue needed?",
  "A HunSource csak azt mondja meg, honnan játszható le egy film. A kezdőképernyő sávjait, a Felfedezés kategóriáit, a borítókat és a leírásokat egy másik kiegészítő adja.":
    "HunSource only tells where a movie can be played from. The rows of the home screen, the categories of Discover, the posters and the descriptions come from another add-on.",
  "Az AIOMetadata nem a miénk: egy önkéntes ingyenes szolgáltatása. A trackereidhez és a HunSource-hoz nem fér hozzá.":
    "AIOMetadata is not ours: it is the free service of a volunteer. It has no access to your trackers or to HunSource.",
  "Az AIOMetadata ingyenes, testre szabható, és magyarul is ad leírásokat. Beállíthatod egyénileg, vagy kezdheted ezzel a kész beállítással: magyar nyelv, 192 katalógus filmekkel, sorozatokkal és animékkel.":
    "AIOMetadata is free, can be customised, and has descriptions in many languages. You can set it up yourself, or start with this ready-made setup: 192 catalogues of movies, series and anime, in Hungarian. The language can be changed under General.",
  "Kész beállítás letöltése": "Download the ready-made setup",
  "Nyisd meg ezt az oldalt: {link}": "Open this page: {link}",
  "Az Import Configuration gombbal töltsd be a letöltött fájlt.":
    "Load the downloaded file with the Import Configuration button.",
  "Az Integrations menüben add meg az MDBList-kulcsodat, enélkül nem enged menteni. A Get Key linkkel ingyen kérhetsz.":
    "Enter your MDBList key in the Integrations menu, it cannot be saved without one. You can get it for free with the Get Key link.",
  "Save Configuration: adj meg egy jelszót, ezzel tudod később módosítani. A kapott Install URL-t ugyanúgy vedd fel a lejátszóba, mint a HunSource címét.":
    "Save Configuration: enter a password, which you will need to change it later. Add the Install URL that you get to the player, just like the address of HunSource.",
  "Tipp: magyar gyűjtemények a Nuvióba": "Tip: Hungarian collections for Nuvio",
  "Mappákba rendezi a Nuvio kezdőképernyőjét: 10 streamingszolgáltató és 22 műfaj, magyar feliratú képekkel. A fenti AIOMetadata-beállítás katalógusait használja, ezért előbb azt vedd fel.":
    "They arrange the home screen of Nuvio into folders: 10 streaming services and 22 genres, with pictures in Hungarian. They use the catalogues of the AIOMetadata setup above, so add that first.",
  "Gyűjtemények letöltése": "Download the collections",
  "Nyisd meg ezt az oldalt, és lépj be azzal a fiókkal, amelyet a Nuvióban is használsz: {link}":
    "Open this page, and sign in with the account that you use in Nuvio: {link}",
  "Az Import gombbal válaszd ki a letöltött fájlt.": "Choose the downloaded file with the Import button.",
  "Nyomd meg az Add collections gombot. A többi gyűjteményed megmarad.":
    "Press the Add collections button. Your other collections stay.",
  "Útmutató és tippek": "Guide and tips",
  "Tetszik? Dobj csillagot!": "Like it? Give it a star",
  "Bemutató felület — mintaadatokkal. Semmi nem mentődik el.":
    "Demo interface — sample data only. Nothing is saved.",
  "Vissza az útmutatóhoz": "Back to the guide",
  Bemutató: "Demo",
  "Ez csak bemutató felület — a módosítások nem mentődnek el.":
    "This is a demo interface — changes are not saved.",
  Tömör: "Short",
  Klasszikus: "Classic",
  Mozi: "Cinema",
  "1 nap 14 óra": "1 day 14 hours",
  Fájlnév: "File name",
  Hangcsatornák: "Audio channels",
  "A hang nyelvei zászlóval": "Languages of the sound with flags",
  "A feliratok nyelvei": "Languages of the subtitles",
  Cím: "Title",
  Év: "Year",
  "Évad és rész": "Season and episode",
  "Kiadó csapat": "Release group",
  Streamingszolgáltató: "Streaming service",
  "Különleges változat": "Edition",
  "Letöltve, vagy a TorBoxon megvan": "Downloaded, or TorBox has it",
  "A TorBox oldala (ajánlói link)": "The site of TorBox (referral link)",
  "Mire jó a TorBox?": "What is TorBox good for?",
  "Ha egy torrent már megvan a TorBoxon, a videó onnan indul: nem foglal helyet a szerveren, és seedelni sem kell. Ha nincs meg, a trackerről indul, és a TorBox is letölti.":
    "If TorBox already has a torrent, the video starts from there: it takes no space on the server, and does not have to be seeded. If not, it starts from the tracker, and TorBox downloads it too.",
  "Ha van TorBox-előfizetésed, a náluk már meglévő videók azonnal indulnak, és nem foglalnak helyet a szervereden.":
    "If you have a TorBox subscription, videos that they already have start at once, and take no space on your server.",
  "A kulcs mentése után a TorBox azt is letölti a te trackerfiókoddal, amit a trackereidről néztek. Ezt utána trackerenként kikapcsolhatod.":
    "Once the key is saved, TorBox also downloads what you watch from your trackers, with your tracker accounts. You can turn this off for each tracker afterwards.",
  "Mely trackerekről töltsön le a TorBox is?": "Which trackers should TorBox download from too?",
  "Amit ezekről néztek, azt a TorBox is letölti, ha még nincs meg nála. A te trackerfiókoddal teszi, és mindig a teljes torrentet tölti le, ami az arányodnál és a seedelésnél is számít. Nézz utána, hogy a tracker engedi-e, és ahol nem, ott vedd ki a pipát.":
    "TorBox also downloads what you watch from these, if it does not have it yet. It does so with your tracker account, and always downloads the whole torrent, which counts for your ratio and for seeding. Find out whether the tracker allows it, and untick it if not.",
  "Letöltöttség (%)": "Downloaded (%)",
  "Ezt nézted legutóbb": "Watched last time",
  "A HunSource elindult: http://192.168.1.10:7070": "HunSource started: http://192.168.1.10:7070",
  "A VPN csatlakozott: Frankfurt #1 (185.199.108.153)": "VPN connected: Frankfurt #1 (185.199.108.153)",
  "Napi biztonsági mentés elkészült (320 KiB).": "Daily backup created (320 KiB).",
  "Napi takarítás kész: 2 torrent törölve, 3 még seedelés alatt marad.":
    "Daily cleanup finished: 2 torrents removed, 3 kept for seeding.",
  "A BitHUmen válaszideje lassú volt (4,2 s), a többi tracker találatai megérkeztek.":
    "BitHUmen responded slowly (4.2 s); results from the other trackers arrived.",
  "Lejátszás elindult: Anna – Kitalalt.Film.2024.2160p.WEB-DL.HUN-PROBA.mkv":
    "Playback started: Anna – Kitalalt.Film.2024.2160p.WEB-DL.HUN-PROBA.mkv",
};
