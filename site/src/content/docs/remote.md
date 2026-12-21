---
title: Elérés otthonon kívülről
description: Tailscale lépésről lépésre, Cloudflare Tunnel és saját név, és hogy melyik mire jó.
---

Alapból a HunSource csak az otthoni hálózatodon érhető el. Ha útközben, a nyaralóban vagy máshol is nézni szeretnéd, három út közül választhatsz:

| | Tailscale | Saját név, nyitott porttal | Cloudflare Tunnel |
| :--- | :--- | :--- | :--- |
| **Kinek jó?** | neked és a családnak | ha olyan eszköz is kell, amelyre Tailscale nem tehető | ha a szolgáltatód nem ad elérhető IP-címet, és van saját domained |
| **Ára** | ingyenes | ingyenes | a domain éves díja |
| **Portnyitás a routeren** | nem kell | 7443 | nem kell |
| **Ki éri el?** | csak a saját eszközeid | bárki, aki ismeri a címet | bárki, aki ismeri a címet |
| **Kell-e app a lejátszó eszközre?** | igen | nem | nem |

**Ha bizonytalan vagy, a Tailscale-t válaszd:** a legegyszerűbb, és a szervered nem lesz kint az interneten.

## Tailscale

A [Tailscale](https://tailscale.com/) egy saját, zárt magánhálózatba köti az eszközeidet, bárhol is vannak. A telefonod a mobilneten is úgy éri el a szervert, mintha otthon lenne. A kapcsolat titkosított, a routereden nem kell semmit beállítani, és személyes használatra ingyenes.

:::note
Ez nem ugyanaz, mint a HunSource **VPN** oldala. Az a torrentek elől rejti el az IP-címedet, a Tailscale pedig téged enged be a szerveredhez. A kettő egyszerre is használható.
:::

### 1. A szerveren

```sh
curl -fsSL https://tailscale.com/install.sh | sh
sudo tailscale up
```

A második parancs kiír egy linket. Nyisd meg bármelyik gépen, és jelentkezz be (például Google-fiókkal). Ez lesz a Tailscale-fiókod.

Synologyn a Csomagközpontból, Windowson a [letöltési oldalról](https://tailscale.com/download) telepítheted.

### 2. A telefonodon

Telepítsd a Tailscale appot az áruházból, lépj be **ugyanazzal a fiókkal**, és kapcsold be. Androidos tévére, Apple TV-re és Fire TV-re is van app.

### 3. Próbáld ki

A szerveren kérdezd le a Tailscale-címét:

```sh
tailscale ip -4
```

Egy `100.`-zal kezdődő címet kapsz. A telefonodon **kapcsold ki a wifit**, és nyisd meg a böngészőben: `http://100.x.y.z:7070`. Ha bejön a HunSource, működik.

Ha csak ezen az egy eszközön használod, kész is vagy: ezen a címen nyisd meg a kezelőoldalt, és innen másold ki a kiegészítő címét.

### 4. Egy cím otthon és útközben

A `100.`-as címet csak az az eszköz éri el, amelyiken fut a Tailscale. A nappali tévéjén viszont sokszor nincs, vagy nem is telepíthető rá. Jobb megoldás, ha **az otthoni címet** teszed elérhetővé a Tailscale-en át. Így mindenhol ugyanaz a kiegészítő működik, és nem kell kétszer felvenned.

A példában a szerver otthoni címe `192.168.1.10`, ezt írd át a sajátodra:

```sh
echo 'net.ipv4.ip_forward = 1' | sudo tee /etc/sysctl.d/99-tailscale.conf
sudo sysctl -p /etc/sysctl.d/99-tailscale.conf
sudo tailscale set --advertise-routes=192.168.1.10/32
```

Utána engedélyezd:

1. Nyisd meg a [Tailscale kezelőoldalán a Machines részt](https://login.tailscale.com/admin/machines).
2. Válaszd ki a szervert. A **Subnets** résznél kattints a **Review** gombra.
3. Pipáld be a címet, és mentsd el.

Mostantól a telefonod a mobilneten is eléri a `http://192.168.1.10:7070` címet, ha be van kapcsolva rajta a Tailscale. A routeredben rögzítsd a szerver címét, hogy ne változzon meg. Az [otthoni HTTPS-cím](../https-vpn/) ugyanígy működik.

### 5. Hogy ne járjon le

A Tailscale alapból 180 naponta újra bejelentkezést kér. A szervernél ezt érdemes kikapcsolni, különben egyszer csak elérhetetlen lesz: a **Machines** oldalon a szerver sorának végén lévő menüben válaszd a **Disable key expiry** lehetőséget.

### Másnak is adnád?

A **Machines** oldalon a szerver menüjében a **Share** meghívót készít. Ő a saját Tailscale-fiókjával fogadja el, és csak ezt az egy gépet látja. Neki a `100.`-as címet add meg, és a HunSource-ban vegyél fel [külön felhasználót](../family/).

### Ha lassú

A `tailscale status` parancs megmutatja, hogyan kapcsolódik az eszközöd. Ha `direct`, akkor közvetlenül. Ha `relay`, akkor egy közvetítőn át, ami lassabb. Ilyenkor próbáld másik hálózatról. A határ általában az otthoni **feltöltési** sebességed: 1080p-hez nagyjából 10–20 Mbit/s kell.

## Saját név, nyitott porttal

A HunSource magától kér ingyenes nevet és tanúsítványt a [HTTPS beállításnál](../https-vpn/). Ehhez a routereden a **7443-as TCP portot** irányítsd a szerverre. A 7070-est ne nyisd meg, mert az nem titkosított.

Nem működik, ha a szolgáltatód közös IP-címet ad (CGNAT). Ezt onnan ismered fel, hogy a routered külső címe más, mint amit egy „mi az IP-címem” oldal mutat. Ilyenkor kérj tőlük saját címet, vagy válaszd a Tailscale-t.

## Cloudflare Tunnel

A Cloudflare Zero Trust része a **Tunnel**: a szervereden egy kis program, a `cloudflared` kapcsolódik kifelé a Cloudflare-hez, és a domaineden át azon keresztül érkeznek a kérések. Nem kell portot nyitnod, és a címed sem látszik.

:::caution[Előbb olvasd el]
A Cloudflare [feltételei](https://www.cloudflare.com/service-specific-terms-application-services/) szerint a hálózatukon át **videót csak a fizetős szolgáltatásaikkal szabad kiszolgálni**. Ha e nélkül filmeket nézel rajta keresztül, korlátozhatják a hozzáférésedet. Filmnézéshez ezért inkább a Tailscale-t ajánljuk.
:::

Ami kell hozzá: Cloudflare-fiók, és egy domain, amelyet a Cloudflare kezel (náluk is vehetsz).

1. **Először állítsd be a HunSource-ot otthonról**, és adj erős jelszót a rendszergazdának. Utána már bárki megnyithatja a belépőoldalt.
2. A [Cloudflare kezelőoldalán](https://dash.cloudflare.com/) nyisd meg: **Networking → Tunnels → Create a tunnel**. Adj neki nevet.
3. A telepítési parancsból csak a **tokent** másold ki: ez a hosszú szöveg a végén. Bánj vele úgy, mint egy jelszóval.
4. A `compose.yaml` fájlban a `hunsource` résznél add meg a leendő címet, és vedd fel mellé a `cloudflared` programot:

   ```yaml
   services:
     hunsource:
       # a többi sor marad
       environment:
         TZ: Europe/Budapest
         HUNSOURCE_PUBLIC_URL: https://film.sajatdomain.hu

     cloudflared:
       image: cloudflare/cloudflared:latest
       restart: unless-stopped
       command: tunnel run
       environment:
         TUNNEL_TOKEN: ide-a-token
   ```

5. Indítsd újra: `docker compose up -d`. A Cloudflare oldalán a tunnel állapota pár másodperc múlva **Healthy**.
6. A tunnel **Routes** lapján: **Add route → Published application**. Add meg az aldomaint (`film`) és a domained, a **Service URL** pedig ez legyen: `http://hunsource:7070`
7. Nyisd meg a `https://film.sajatdomain.hu` címet, és a **Lejátszó** oldalról vedd fel újra a kiegészítőt.

Amire figyelj:

- A `HUNSOURCE_PUBLIC_URL` miatt **minden** lejátszó ezt a címet kapja, az otthoniak is. Alapból így otthon is az interneten (a Cloudflare-en) át megy a film — ezt a lenti [Split-DNS](#split-dns-helyben-közvetlenül-kívülről-tunnelen-át) megoldással tudod elkerülni.
- A Cloudflare Access belépőoldalát ne tedd az egész cím elé: a lejátszók nem tudnak belépni rajta. Ha a kezelőoldalt véded vele, az `/api` útvonalat hagyd szabadon — vagy még jobb, ha a lenti `Path` szűrővel az adminfelületet egyáltalán ki sem engeded az internetre.

### Gyorsítótár (Caching) kikapcsolása

Ha Cloudflare Tunnelen át nézel tartalmat, érdemes kikapcsolni a Cloudflare gyorsítótárazását erre az aldomainre:

1. A Cloudflare kezelőoldalán válaszd ki a domained, majd nyisd meg: **Caching → Cache Rules → Create rule**.
2. A feltételnél állítsd be: **Hostname** `equals` `film.sajatdomain.hu`.
3. A **Cache eligibility** résznél válaszd a **Bypass cache** opciót, majd mentsd el (**Deploy**).
4. A **Speed → Optimization** menüben érdemes a **Rocket Loader**-t is kikapcsolva hagyni, hogy ne nyúljon bele a válaszokba.

Így a Cloudflare edge-szerverei nem próbálják eltárolni a videó-, felirat- vagy streamlistás válaszokat (és a lejátszók `Range` kérései is megbízhatóbban mennek át).

:::note
A **Bypass cache** csökkenti a problémák esélyét, de **önmagában nem jelent garanciát** a tiltás ellen: a Cloudflare feltételei a hálózatukon át proxizott videóforgalmat a gyorsítótár kikerülése mellett is korlátozhatják. Ezért érdemes mellé otthonra a [Split-DNS](#split-dns-helyben-közvetlenül-kívülről-tunnelen-át) beállítása (hogy az otthoni nagy forgalom egyáltalán ne menjen át a Cloudflare-en), vagy távolról a Tailscale használata.
:::

### Csak a lejátszók útvonalainak megnyitása (szűk Path szűrő)

Ha a tunnelnél üresen hagyod a **Path** mezőt, a teljes adminfelület belépőoldala is kikerül az internetre. Ezt elkerülheted, ha a tunnel **Routes → Published application** beállításánál a **Path** mezőbe (egy sorban) ezt a Go-kompatibilis reguláris kifejezést adod meg:

```txt
^/(logo\.png|api/[^/]+/(stremio(-[A-Za-z0-9_-]+)?/(manifest\.json|(catalog|meta|stream|subtitles)/[^/]+/[^/]+(/[^/]+)?\.json)|stream/[^/]+|subtitles/[^/]+(/[^/]+)?))$
```

| Mit enged át? | Mire kell? |
| :--- | :--- |
| `/logo.png` | A kiegészítő ikonja a lejátszókban |
| `/api/<kulcs>/stremio.../manifest.json` | A Stremio / Nuvio kiegészítő leírója |
| `/api/<kulcs>/stremio.../(catalog\|meta\|stream\|subtitles)/...json` | Katalógusok, keresés, forrás- és feliratlisták |
| `/api/<kulcs>/stream/<token>` | A videófolyam lejátszása |
| `/api/<kulcs>/subtitles/<token>(/<fájlnév>)` | A feliratfájlok letöltése |

**Mit tilt le kívülről?** A főoldalt (`/`), a bejelentkezést és a teljes webes kezelőfelületet (`/web/...`), így az adminoldal csak otthonról vagy Tailscale-en érhető el.

- Ne maradjon a tunnelben ugyanerre a domainre egy másik, minden útvonalat átengedő szabály a szűk útvonal alatt.
- A `Path` minta csak az útvonal alakját korlátozza — az API-kulcsok és lejátszási tokenek érvényességét továbbra is a HunSource ellenőrzi.

Képekkel, CasaOS-sel és domainvásárlással együtt a [stremio-ncore-addon leírása](https://github.com/detarkende/stremio-ncore-addon/blob/master/docs/installation-guides/beginners/remote-with-domain.md) mutatja be a tunnel létrehozását. Ott a kiegészítő más, és azóta a Cloudflare menüi is változhattak, de a lépések ugyanazok.

### Cloudflare nyilvános cím nélkül

A Zero Trust magánhálózatként is használható, a Tailscale-hez hasonlóan: a tunnelhez a szerver otthoni címét veszed fel (**Networking → Routes → Create route → Tunnel CIDR**), az eszközeidre pedig a Cloudflare One Client kerül. Több beállítást igényel, mert alapból kihagyja az otthoni címeket. A [hivatalos leírás](https://developers.cloudflare.com/cloudflare-one/networks/connectors/cloudflare-tunnel/private-net/cloudflared/connect-cidr/) végigvezet rajta.

## Split-DNS: helyben közvetlenül, kívülről tunnelen át

Ha saját domaint (pl. `https://film.sajatdomain.hu`) használsz Cloudflare Tunnellel vagy fordított proxyval, alapból a nappali tévéje is kimegy az internetre, majd onnan jön vissza a szerveredre. A **Split-DNS** (belső DNS-átírás) ezt oldja meg úgy, hogy közben **minden eszközön egyetlen kiegészítő-cím** marad.

### Miért jó?

- **Otthon közvetlenül, helyi hálózaton (LAN / Wi-Fi) megy a videó.** A 4K-s remuxok is teljes helyi sebességgel indulnak, és nem terhelik az internetes feltöltési/letöltési sávszélességedet.
- **Nem megy át a Cloudflare-en az otthoni lejátszás.** Otthonról nézve nem sérti a Cloudflare videostreamelési feltételeit, és kisebb a késleltetés.
- **Egyetlen cím mindenhol.** Amint elhagyod az otthoni Wi-Fi-t (mobilnet, nyaraló), ugyanez a `https://film.sajatdomain.hu` cím automatikusan a nyilvános DNS-en (Cloudflare Tunnelen) át ér el — a lejátszóban semmit nem kell átállítani.

### Mire van szükség hozzá?

1. **Helyi DNS-szerver** az otthoni hálózaton — leggyakrabban **AdGuard Home** vagy **Pi-hole** (vagy olyan router, amely támogatja a helyi DNS-bejegyzéseket, pl. OpenWrt, UniFi, MikroTik).
2. **Helyi fordított proxy érvényes HTTPS-tanúsítvánnyal** a szerveren (pl. **Caddy**), mert a lejátszók a `https://film.sajatdomain.hu` címet a 443-as porton hívják, ezért otthon is érvényes tanúsítványt várnak ugyanahhoz a domainhez.

### 1. Helyi DNS-átírás beállítása (AdGuard Home)

1. Nyisd meg az AdGuard Home felületén: **Szűrők → DNS-átírások → DNS-átírás hozzáadása** (*Filters → DNS rewrites → Add DNS rewrite*).
2. Add meg a domained és a szervered **belső IP-címét** (a példában `192.168.1.10`):
   - **Domain:** `film.sajatdomain.hu`
   - **Válasz:** `192.168.1.10`
3. *(Pi-hole esetén ugyanez: **Local DNS → DNS Records**.)*
4. A **routered DHCP-beállításaiban** állítsd be DNS-szervernek az AdGuard Home IP-címét, és **ne hagyj meg másodlagos külső DNS-t** (pl. `8.8.8.8` vagy `1.1.1.1`), különben a tévé vagy a telefon kikerülheti a helyi átírást.

### 2. Helyi HTTPS-proxy érvényes tanúsítvánnyal (Caddy + Cloudflare DNS-01)

Mivel a szerverednek otthon is érvényes HTTPS-tanúsítványt kell adnia a `film.sajatdomain.hu` névre, a legegyszerűbb a **Caddy** használata **DNS-01 hitelesítéssel**. Ehhez **nem kell megnyitnod a 80-as vagy 443-as portot** a routeren: a Caddy a Cloudflare API-n keresztül igazolja a domaint, és automatikusan megújítja a tanúsítványt.

1. A [Cloudflare kezelőoldalán](https://dash.cloudflare.com/profile/api-tokens) hozz létre egy API-tokent a **Edit zone DNS** sablonnal (csak a saját domainedre korlátozva).
2. Hozz létre egy `Caddyfile` fájlt a szerveren:

   ```txt
   film.sajatdomain.hu {
       tls {
           dns cloudflare {env.CLOUDFLARE_API_TOKEN}
       }
       reverse_proxy http://127.0.0.1:7070
   }
   ```

3. Vedd fel a Caddy-t a `compose.yaml` fájlba (olyan Caddy image-dzsel, amelyben benne van a `cloudflare` DNS-bővítmény):

   ```yaml
   services:
     caddy:
       image: serfriz/caddy-cloudflare:latest
       restart: unless-stopped
       network_mode: host
       environment:
         CLOUDFLARE_API_TOKEN: ide-a-dns-token
       volumes:
         - ./Caddyfile:/etc/caddy/Caddyfile:ro
         - ./caddy-data:/data
         - ./caddy-config:/config
   ```

:::note
Ha a HunSource nem `network_mode: host`-ban fut, hanem közös Docker-hálózaton a Caddyvel, a `Caddyfile`-ban `reverse_proxy http://hunsource:7070` szerepeljen, a Caddy konténernél pedig add meg a `ports: ["443:443"]` porttovábbítást. A HunSource saját, 7443-as beépített HTTPS-ét ilyenkor nem kell bekapcsolni.
:::

### 3. Ellenőrzés

- **Otthonról (Wi-Fi / LAN):** futtass le egy DNS-lekérdezést bármelyik otthoni gépről:

  ```sh
  nslookup film.sajatdomain.hu
  ```

  A válasznak a szerver **belső IP-címének** (`192.168.1.10`) kell lennie, nem egy Cloudflare IP-nek.
- **Otthonon kívül (telefonon, Wi-Fi kikapcsolva):** nyisd meg a `https://film.sajatdomain.hu` címet — ekkor a nyilvános DNS-en (Cloudflare Tunnelen) át töltődik be.
- **Ha mégis kimegy az internetre:** több okostévé, Android-eszköz és böngésző alapból saját titkosított DNS-t (*Privát DNS* / *DNS over HTTPS*) használ, ami megkerüli a router DHCP-vel adott DNS-szerverét. Kapcsold ki az eszközön a Privát DNS-t az otthoni hálózaton (vagy a routeren tiltsd a kimenő 53-as / 853-as DNS-portokat az AdGuard Home kivételével).

## Fordított proxy

Ha már van saját proxyd (Caddy, Nginx, Traefik), irányítsd a 7070-es portra, és add meg a kinti címet a `compose.yaml` fájlban:

```yaml
    environment:
      HUNSOURCE_PUBLIC_URL: https://film.sajatdomain.hu
```
