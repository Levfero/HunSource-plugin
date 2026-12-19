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

- A `HUNSOURCE_PUBLIC_URL` miatt **minden** lejátszó ezt a címet kapja, az otthoniak is. Így otthon is az interneten át megy a film.
- A Cloudflare Access belépőoldalát ne tedd az egész cím elé: a lejátszók nem tudnak belépni rajta. Ha a kezelőoldalt véded vele, az `/api` útvonalat hagyd szabadon.

Képekkel, CasaOS-sel és domainvásárlással együtt a [stremio-ncore-addon leírása](https://github.com/detarkende/stremio-ncore-addon/blob/master/docs/installation-guides/beginners/remote-with-domain.md) mutatja be a tunnel létrehozását. Ott a kiegészítő más, és azóta a Cloudflare menüi is változhattak, de a lépések ugyanazok.

### Cloudflare nyilvános cím nélkül

A Zero Trust magánhálózatként is használható, a Tailscale-hez hasonlóan: a tunnelhez a szerver otthoni címét veszed fel (**Networking → Routes → Create route → Tunnel CIDR**), az eszközeidre pedig a Cloudflare One Client kerül. Több beállítást igényel, mert alapból kihagyja az otthoni címeket. A [hivatalos leírás](https://developers.cloudflare.com/cloudflare-one/networks/connectors/cloudflare-tunnel/private-net/cloudflared/connect-cidr/) végigvezet rajta.

## Fordított proxy

Ha már van saját proxyd (Caddy, Nginx, Traefik), irányítsd a 7070-es portra, és add meg a kinti címet a `compose.yaml` fájlban:

```yaml
    environment:
      HUNSOURCE_PUBLIC_URL: https://film.sajatdomain.hu
```
