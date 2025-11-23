## Második rész:

### Step 1: Iptables

Elsőnek telepíteni kell a tűzfalat:

``` sh
sudo apt-get update
sudo apt-get install -y iptables iptables-persistent netfilter-persistent
```

A telepítés közben engedélyeztem, hogy a jelenlegi szabályok bekerüljenek a perzisztens fájlba, a `netfilter-persistent` pedig gondoskodik azért, hogy az újraindulás után is betöltődjön a mentés.

Ezt követően a biztonság kedvéért átnéztem a docker-compose.yml-t, de úgy véltem, hogy annak módosítására nincs szükség, mivel a konténerek kizárólag belső hálózaton kommunikálnak, kivéve a 80-as és 443-ast, ezeket majd le kell kezelni a tűzfalon.

Ezt követően a tűzfal beállítására létrehoztam a `setup-firewall.sh` file-t.

Firewall magyarázata:

- Meglévő konfiguráció törlése
- Szabályfile írása
  - Minden típusra alapbeállítás a tiltás
  - Már elkezdett kommunikációra válaszok engedélyezése
  - Bejövő SSH-ra engedélyezés
  - Kimenő engedélyezés DNS-ra, NTP-re, WEB-re és SSH-ra
  - Docker szabályok beállítása:
    - Befelé csak a 80-as és 443-as Port és logoljon, de csak az új csomagokat
    - Engedjük is be a WEB-es portokat
    - Az összes belső bridge-en engedélyezett a "kimenő" és "bejövő" forgalom
      - Bár a docker fő (docker0) hálózatán jelenleg nincs forgalom, azonban inkább beraktam engedélyezve
  - Az összes eddig át nem engedett csomag naplózása, majd eldobása
- Meglévő szabályok frissítése

Majd a `setup-firewall.sh`-t futtattam, hogy átírjam a tűzfal szabályokat, majd a `sudo systemctl restart docker` paranccsal újraindítottam a dockert, hogy a belső működést újrainicializálja.

### Step 2: VPN

#### Telepítés:

A VPN-hez a WireGuard-ot választottam, mivel a visszejelzések alapján gyorsabb, egyszerűbben konfigurálható és illeszkedik a feladat elvárásaihoz.

Elsőnek telepítettem a szükséges csomagot:

```sh
sudo apt-get update
sudo apt-get install -y wireguard
```

Létrehoztam a wireguard kulcs mappáját és beállítottam, hogy csak a root férjen hozzá:

```sh
sudo mkdir -p /etc/wireguard/keys
sudo chmod 700 /etc/wireguard/keys
```

Végül legeneréltam a server kulcsát: `wg genkey | sudo tee /etc/wireguard/keys/server_private.key | wg pubkey | sudo tee /etc/wireguard/keys/server_public.key`

Emellett legeneráltam a kliens kulcsokat is: `wg genkey | sudo tee /etc/wireguard/keys/client_private.key | wg pubkey | sudo tee /etc/wireguard/keys/client_public.key`

#### Konfigurálás:

Beállítottam a wirefuard config-ját a `/etc/wireguard/wg0.conf` fájlban:

```yml
[Interface]
Address = 10.100.0.1/24
ListenPort = 51820
PrivateKey = XXX

[Peer]
PublicKey = XXX
AllowedIPs = 10.100.0.2/32
```

Ezt követően pedig módosítottam a `setup-firewall.sh`-t: Engedélyeztem a fent beállított 51820-as UDP portot, valamint a belső wg0 hálózaton minden forgalmat.

Majd beállítottam a saját gépemen is a wireguard-ot:

```yml
[Interface]
Address = 10.100.0.2/32
PrivateKey = XXX

[Peer]
PublicKey = XXX
Endpoint = 152.66.211.101:51820
AllowedIPs = 10.100.0.0/24
PersistentKeepalive = 25
```

Végül a `sudo wg-quick up wg0` paranccsal elindítottam a wireGuard-ot, majd engedélyeztem az automatikus indulást a `sudo systemctl enable wg-quick@wg0` paranccsal.

### Step 3: DNS

Mivel az enyém a `csalex.dev`, amely cloudflare-re van bekötve, így ezt konfiguráltam be úgy, hogy `sec.csalex.dev` irányítson a gép IP címére. Emellett a cloudflare lehetővé teszi azt is, hogy az IP-t átproxy-zza, így automatikusan biztosítva a biztonságot.

#### DNSSEC:

Bár a domaint a cloudflare kezeli, de a porkbun oldalon vannak regisztrálva, így először a cloudflaren engedélyeztem a DNSSEC-et, ami megadta a `keyTag`, a `alg`, a `digestType` és a `digest` értékeket. Ezek után átmentem a porkbun oldalra, ahol szintén megkerestem a DNSSEC beállításokat és bevittem ezeket az adatokat.

Az alábbi [képen](https://dnsviz.net/) látszik, hogy a DNSSEC rendben van:

![csalex.dev](./csalex.dev.png)

### Step 4: Operációs rendszer


