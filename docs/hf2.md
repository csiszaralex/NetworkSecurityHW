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

Ezt követően pedig módosítottam a `setup-firewall.sh`-t: Engedélyeztem a fent beállított 51820-as UDP portot, valamint a belső wg0 hálózaton minden forgalmat, illetve kivettem a kívülről 22-es port beengedését.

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

A HTTPS kapcsolat biztosításához a Cloudflare Origin CA által generált tanúsítványokat használtam (Universal SSL Full Strict módban), amelyeket felmásoltam a szerverre és beállítottam az Nginx konfigurációjában a korábbi önaláírt/ideiglenes tanúsítványok helyett.

Az alábbi [képen](https://dnsviz.net/) látszik, hogy a DNSSEC rendben van:

![csalex.dev](./csalex.dev.png)

### Step 4: Operációs rendszer

#### SSH

Módosítottam az `sudo nano /etc/ssh/sshd_config` filet, hogy az alábbiak benne legyenek:

```
# Root belépés tiltása
PermitRootLogin no
# Jelszavas belépés tiltása - kivéve PAM
PasswordAuthentication no
ChallengeResponseAuthentication no
UsePAM yes
# Üres jelszavak tiltása
PermitEmptyPasswords no
# X11 tiltás - grafikus alkalmazások ellen
X11Forwarding no
# Max próbálkozás bruteForce ellen
MaxAuthTries 3
```

#### MFA

Először telepítettem a szükséges csomagot:

```sh
sudo apt-get update
sudo apt-get install -y libpam-google-authenticator
```

Ezt követően futattam a `google-authenticator` parancsot.

Miután beállítottam a belépést, azt is beállítottam, hogy a sudo használatához is MFA kód (token) és jelszó szükséges legyen. Ehhez a `sudo nano /etc/pam.d/sudo` fileba írtam bele a `auth required pam_google_authenticator.so` sort.

#### Webes jogok minimalizálása

A következő fájlokra tettem szigorúbb jogokat:

```sh
# Certs
chmod 700 nginx/ssl
chmod 600 nginx/ssl/*.key
chmod 644 nginx/ssl/*.crt
# Configs
chmod 644 nginx/conf.d/*.conf
chmod 644 docker-compose.yml
# Files and folders
find frontend -type d -exec chmod 755 {} \;
find frontend -type f -exec chmod 644 {} \;
# httpasswd
chmod 644 nginx/auth/.htpasswd
```

#### Automatikus biztonsági frissítések

Választott módszernek azt választottam, hogy a biztonsági frissítések automatikusan telepítve legyenek.

Ehhez először telepítettem a szükséges csomagokat:

```sh
sudo apt-get install -y unattended-upgrades apt-listchanges
```

Majd futtattam a konfigurációt: `sudo dpkg-reconfigure -plow unattended-upgrades`

### Step 5: Behatolásdetektálás

A feladathoz a `suricata`-t választottam. A csomagok telepítésével kezdtem:

```sh
sudo apt-get update
sudo apt-get install -y suricata
```

Ezt követően beleírtam a `/etc/suricata/rules/local.rules` fileba a következőt:

```sh
# --- ICMP PING (Bárhonnan a belső háló felé) ---
alert icmp any any -> any any (msg:"ICMPv4 PING Detect"; itype:8; sid:1000001; rev:2; classtype:icmp-event;)
alert icmpv6 any any -> any any (msg:"ICMPv6 PING Detect"; itype:128; sid:1000004; rev:1; classtype:icmp-event;)

# --- WEB ATTACK (/etc/passwd) ---
alert tcp any any -> any 80 (msg:"WEB-ATTACK /etc/passwd kiserlet"; content:"/etc/passwd"; nocase; sid:1000002; rev:1; classtype:web-application-attack;)

# --- WEB ATTACK (SQL Injection) ---
alert tcp any any -> any 80 (msg:"WEB-ATTACK SQL Injection kiserlet"; content:"UNION"; nocase; content:"SELECT"; nocase; distance:0; sid:1000003; rev:2; classtype:web-application-attack;)
```

Mentést követően pedig a `sudo suricata -S /etc/suricata/rules/local.rules -i eth0` paranccsal frissítettem a szabályrendszert.

Mivel a szolgáltatás virtuális környezetben fut, a hálózati kártya checksum offloading funkciója miatt a Suricata hibásnak érzékelheti a csomagokat. Ennek elkerülésére a `/etc/suricata/suricata.yaml` fájlban kikapcsoltam az ellenőrzést: `checksum-validation: no`.

#### Teszt adatok generálása

Egy terminálban fittattam a `sudo tail -f /var/log/suricata/fast.log` parancsot, hogy lássam a logok alakulását.

##### Ping

A `ping 152.66.211.101` parancsot futtatva a csak Request Time Out-ot kaptam, mivel a tűzfal megszűri ezeket a kéréseket.

##### Web

A `curl "http://152.66.211.101/index.php?user=../../../../etc/passwd"` parancsot futtattam a következő szabály tesztelésére. Ekkor ez a sor kerólt a log-ba:

```
11/23/2025-23:23:07.728193  [**] [1:1000002:1] WEB-ATTACK /etc/passwd kiserlet [**] [Classification: Web Application Attack] [Priority: 1] {TCP} 185.6.158.138:11632 -> 152.66.211.101:80
```

##### SQL Injection

A `curl "http://152.66.211.101/search?q=UNION%20SELECT"` parancsot futtattam a következő szabály tesztelésére. Ekkor ez a sor kerólt a log-ba:

```
11/23/2025-23:28:28.802289  [**] [1:1000003:2] WEB-ATTACK SQL Injection kiserlet [**] [Classification: Web Application Attack] [Priority: 1] {TCP} 185.6.158.138:11650 -> 152.66.211.101:80
```

