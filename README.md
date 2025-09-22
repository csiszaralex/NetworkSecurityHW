# Számítógép- és hálózatbiztonság házi feladat

A házi feladat célja, hogy a hallgatók megismerkedjenek azzal, hogyan kell egy bonyolultabb alkalmazást biztonságos módon üzemeltetni.

A feladatokat egy, a hallgató által telepített Linux virtuális gépen kell megoldani (Debianon vagy valami azon alapuló disztribúción, ettől az oktatókkal való előzetes egyeztetés esetén lehet csak eltérni).

Első lépésben az alkalmazást konténerizált környezetben való futásra alkalmassá kell tenni, valamint a konténereket úgy konfigurálni, hogy a lehető legtöbb, a platform által nyújtott biztonsági funkciót felhasználjuk.

A feladat második részében ezt a futtató környezetet kell biztonságossá tenni. A virtuális gép futhat a BME cloudban, kereskedelmi cloud szolgáltatónál vagy saját infrastruktúrán is. A környezet kiválasztásánál vegye figyelembe a feladat részletes kiírását.

## Általános elvek

A feladatot önállóan kell megoldani, de a feladat megoldása közben a többi hallgatóval és oktatóval való konzultáció megengedett (sőt, ajánlott). A feladat megoldása közben Internet és MI használható, de a feladat elkészítőjének a felelőssége, hogy a külső forrásból származó adatokat ellenőrizze és jelölje. A feladat megoldása közben a BME VIK MI használattal kapcsolatos elvei az irányadók és alkalmazandók: https://vik.bme.hu/hallgatoknak/altalanos/mi-hasznalat-ajanlasok 

A feladatok megoldását dokumentálni kell. A dokumentációt a hallgató saját kapcsolódó repo wikijébe kell rakni. A dokumentáció hivatkozhat a repo egyéb fájljaira, aminek alapján a megoldásnak reprodukálhatónak kell lennie (a repo alapvetően a konfigurációs fájloknak, és saját szoftvereknek van). A reprodukciónak nem kell automatizálhatónak lennie (nem szükséges CI/CD használata vagy Infrastructure as Code szoftverek, de természetesen ezek is elfogadottak). Minden feladat dokumentációjának tartalmaznia kell minden fontosabb parancsot (kimásolható módon nem képként), érdekesebb konfiguráció részletet magyarázattal, és a helyes működés ellenőrzését. A dokumentációnak ezen kívül a tervezési szempontokat és a döntéseket is tartalmaznia kell alátámasztó indoklással, tehát a dokumentáció alapján a féléves munkának követhetőnek és értékelhetőnek kell lennie. A megoldott feladatok tesztelése is a dokumentáció részét képezi.

### Pontozás

Mindkét részfeladatra 25-25 pont kapható. Az első rész alfeladatai 6 pontot érnek, kivéve az adatbázis beállítást, ami 7 pontos. A második részben minden részfeladat 5-5 pontot ér.

## Konzultáció

Amennyiben a házi feladat valamely részével kapcsolatban kérdése van, az alábbi oktatókat célszerű felkeresni:
- Első rész: Nagy Roland (rnagy@crysys.hu)
- Második rész: Holczer Tamás (holczer@crysys.hu)

## Az alkalmazás

A feladat megoldása során egy kész alkalmazást kell felhasználni, aminek lehetnek ismert (és esetleg ismeretlen) gyengeségei is. Az alkalmazást nem kell kijavítani (erről szól a szakirány másik tárgya), hanem olyan környezetet kell teremteni, ahol a sérülékenységek kihasználásból származó kockázat minimalizálható.

Az alkalmazás egy jegyzetkészítő és -kezelő alkalmazás, ami egy Python 3-ban írt backend részből és egy statikus fájlokból álló webes kliensből áll. A futáshoz a backendnek szüksége van bizonyos Python csomagokra, valamint két adatbázis szerverre (Redis-re cache-eléshez és PostgreSQL-re hosszútávú adattároláshoz).

Tudnivalók a backend-del kapcsolatban:
- Az alkalmazást az `app.py` fájlon keresztül lehet elindítani
- Az alkalmazás az 5000-es porton vár beérkező HTTP csomagokra
- A következő környezeti változók segítségével lehet konfigurálni:
	- `POSTGRES_HOST`: domain név/IP cím, amin keresztül a PostgreSQL elérhető
	- `POSTGRES_PORT`: tcp port amin a PostgreSQL elérhető
	- `POSTGRES_USER`: felhasználónév, amivel a PostgreSQL-hez lehet csatlakozni
	- `POSTGRES_PASSWORD`: jelszó, amivel a PostgreSQL-hez lehet csatlakozni
	- `POSTGRES_DB`: a PostgreSQL adatbázis neve, amiben az adatokat tároljuk
	- `REDIS_HOST`: domain név/IP cím, amin keresztül a Redis elérhető
	- `REDIS_PORT`: tcp port amin a Redis elérhető
	- `REDIS_PASSWORD`: jelszó, amivel a Redis-hez lehet csatlakozni

## Előkészületek

A feladatok elkészítése előtt az alábbi lépések javasoltak:

1. Forkolja le ezt a repot a saját névterébe. A feladat megoldását a forkolt repo wikijébe dokumentálja.
2. Olvassa végig a feladatokat, hiszen a későbbi feladatok megoldását nagyban könnyítheti vagy nehezítheti egy korábbi döntés.

## Feladatok az első részben

### 1. Feladat - konténerizálás

A giten található backend alkalmazásból (`backend` mappa) készítsen egy konténer image-et úgy, hogy az megfeleljen az alábbi követelményeknek:
- Az alkalmazásnak működnie kell
	- Ehhez szükség van a konténerben egy Python futtatókörnyezetre és a projekt dependenciáinak telepítésére (`requirements.txt`)
- Az alkalmazás ne a `root` user nevében fusson
- Az alkalmazásnak ne legyen jogosultsága módosítani a saját fájljait

A konténer image létrehozásával kapcsolatban az alábbi anyagok átolvasását ajánljuk (nem kötelező Docker-t használni, más technológiát is választhat):
- https://www.docker.com/101-tutorial/
- https://docs.docker.com/build/concepts/dockerfile/
- https://docs.docker.com/reference/dockerfile/

A base image kiválasztásakor ügyeljen arra, hogy az a lehető legkisebb legyen, illetve, hogy a lehető legkevesebb ismert sérülékenységet tartalmazza. Ennek ellenőrzéséhez elérhető több nyílt forráskódú eszköz is (pl. Docker Scout, Trivy), válasszon ki legalább egyet és vizsgáljon meg több lehetséges base image-et is. Dokumentálja, hogy melyeket ellenőrizte le és mi alapján választott közülük.

### 2. Feladat - adatbázisok

Az alkalmazásnak szüksége van két adatbázis szerverre is a megfelelő működéshez. Ezen adatbázisokat szintén konténerek formájában kell futtatni, azonban ezekhez használhat mások által készített, szabadon letölthető image-eket is.

Több konténer egyidejű futtatásához ajánljuk a Docker Compose eszközt, ami segítségével egy YAML fájlon keresztül konfigurálható az összes konténer. Amennyiben nem Docker segítségével akarja megoldani a feladatot, használhat a Docker Compose helyett valamilyen alternatív megoldást, viszont azt dokumentálja olyan részletességgel, hogy az is meg tudja érteni, aki nem ismeri az adott eszközt.

Docker Compose dokumentáció: https://docs.docker.com/compose/

Követelmények:
- Mindkét adatbázis használjon autentikációt
- A szükséges jelszavakat **NE** hardcode-olja bele a compose fájlba
- Mindkét adatbázis konténer legyen perzisztens, vagyis ne vesszen el az adat, amit a db-k tárolnak, ha a konténer újraindul
- Amennyiben szükséges egy fájlon keresztül konfigurálni valamelyik adatbázist, ezt a config fájlt **NE** égesse be a konténerbe egy saját image létrehozásával, hanem mountolja fel a hoston létrehozott fájlt a konténerbe. Mountolja a fájlt read-only módban, hogy a konténeren belülről ne lehessen módosítani. (Ez a technika később is alkalmazandó minden olyan esetben, ahol egy fájlt kell felmountolni egy konténerbe és nem összeegyeztethetetlen az alkalmazás funkcionalitásával.)

Az adatbázis image-ek esetében is végezze el az image sérülékenység vizsgálatát ugyanúgy, mint a backend base image esetében!

Azt, hogy az alkalmazás sikeresen tudott-e kapcsolódni mindkét adatbázishoz, a `/api/health` endpointra küldött HTTP GET lekérdezésekkel tesztelheti.

### 3. Feladat - reverse proxy

Szeretnénk a webalkalmazást egy reverse proxy-n keresztül elérni, valamint a frontend alkalmazást is ez fogja kiszolgálni. Ehhez tetszőleges megoldást alkalmazhat, amennyiben az támogatja az alábbi funkciókat:
- Statikus fájlok kiszolgálása
- HTTP forgalom továbbítása a `Host` header alapján (csak akkor továbbítja a forgalmat a Python alkalmazásnak, ha azt a megfelelő néven keresi a felhasználó)
- SSL/TLS
- A process-ek, amelyek a forgalom továbbításáért felelnek, nem a `root` user nevében futnak

Néhány széles körben használt megoldás, amelyek támogatják ezeket a funkciókat: Apache, Nginx és HAproxy.

Követelmények:
- Tesztelés céljából a  `hf1.cns.crysys.hu` néven legyen elérhető a webalkalmazás (ennek teszteléséhez vegye fel a `127.0.0.1 hf1.cns.crysys.hu` sort a `/etc/hosts` (Mac & Linux) vagy `C:\Windows\System32\drivers\etc\hosts` (Windows) fájlba)
	- A `/` útvonalon a `frontend` mappa tartalmát szolgálja ki, amit a host gépről mountoljon fel a konténerbe
	- A `/api` útvonalra érkező kéréseket továbbítsa a backend konténernek
	- A `frontend/script.js` fájl második sorában változtassa meg a `API_BASE_URL` változó értékét, hogy a frontend a megfelelő URL-en próbálja elérni a backendet 
- A 80-as porton érkező HTTP kéréseket automatikusan irányítsa át a 443-as portra, ahol HTTPS-en szolgálja ki a beérkező kéréseket
- Állítson be TLS-t a következő követelményeknek megfelelően:
	- Önaláírt tanúsítvány használata elegendő, nem szükséges saját PKI-t létrehozni vagy valódi CA-től tanúsítványt szereznie (ez egy későbbi feladat lesz)
	- A használt kulcs legyen legalább 4096 bites RSA, vagy azzal ekvivalens erősségű, Elliptic Curve alapú kulcs
	- A kulcsot csak a root usernek legyen joga olvasni
	- A kulcsot és a tanúsítványt is read-only módban mountolja fel a konténerbe
	- A kulcsot nem kötelező jelszóval védeni, amennyiben viszont mégis ezt választja, a kulcsot tartalmazó fájlt is legalább ugyanúgy védje, mint magát a kulcsot
- A webalkalmazás sajnos nem támogat semmiféle autentikációt, ami egy production környezetben elfogadhatatlan. A cél, hogy ezt a problémát **NE** azzal oldjuk meg, hogy belefejlesztjük az alkalmazásba a hiányzó funkcionalitást. Erre egy lehetőség a HTTP Basic Auth, amikor a böngésző kér egy felhasználónév-jelszó párt és ezt minden HTTP kérésben továbbítja a webszervernek (esetünkben a reverse proxy-nak). Állítson be HTTP Basic Auth-ot, vagy ha ismer erre a problémára valami modernebb megoldást (pl. OAuth Proxy), használja azt az autektikáció implementálására.
- Opcionálisan alkalmazza a DevSecOps Szoftverbiztonság labor során tanultakat (amennyiben már elvégezte ezt a labort), hogy még biztonságosabbá tegye az alkalmazást.

### 4. Feladat - hálózati szeparáció

A négy konténeren végezzen hálózat szeparációt úgy, hogy teljesüljenek a következő követelmények:
- Csak a reverse proxy 80-as és 443-mas portja legyen forwardolva a host gép 80-as és 443-mas portjára
- A reverse proxy csak a backendet érje el
- A backend érje el mindkét adatbázist
- Az adatbázisok ne tudják elérni egymást
- Tesztelje és dokumentálja, hogy sikeresen el tudta-e szeparálni egymástól azokat a konténereket, amiknek nem kell tudniuk elérni egymást

## Feladatok a második részben

### 1. Feladat - Tűzfal

A futtató VM-en érje el, hogy csak a feltétlenül szükséges szolgáltatásokat lehessen kívülről elérni. Ezen kívül belülről is csak a működéshez feltétlenül szükséges külső erőforrásokat lehessen elérni. A megoldás során a felhasznált tűzfal az alábbi követelményeknek mindenképp feleljen meg:
 - a tűzfal a VM-en fut, a VM elindítása után automatikusan aktiválódik és a szabályai betöltődnek
 - a tűzfal képes állapot alapon szűrni
 - a tűzfal naplózza a webalkalmazáshoz érkező kapcsolatokat
 - a tűzfal naplózza az elutasított kapcsolatokat
 - tesztelje a tűzfal helyes beállításait

A feladat megoldása során bármilyen széles körben alkalmazott, a specifikációnak megfelelő tűzfal megoldás elfogadott. Közvetlenül a VM-en futtatott tűzfal a javasolt, de elfogadható egy dedikált tűzfal VM használata is megfelelő indoklás mellett. Pár javasolt eszköz, amivel biztos megoldható a feladat (a lista messze nem teljes, más is választható):

 - `iptables` és `iptables-persistent`
 - `ufw`
 - `nftables`

### 2. Feladat - Management elérés

A futtató VM-et távolról elérhetővé kell tenni. A távoli üzemeltetés legalább SSH elérést kell jelentsen, de egyéb komplexebb megoldások is elfogadhatóak. A távoli elérést a lehető legbiztonságosabbá kell tenni, amihez VPN megoldás használata elvárt.

A VPN protokollnak az alábbi követelményeknek kell megfelelnie:
 - a kommunikáció titkosított
 - a kommunikáció integritásvédett
 - a kommunikáló felek azonosítottak
 - a kommunikációt védő algoritmusok a feladat kiadásának időpontjában széles körben elfogadottak
 - tesztelje a vpn helyes működését

A feladat megoldása során bármilyen széles körben alkalmazott, a specifikációnak megfelelő vpn megoldás elfogadott. A VPN szolgáltatás futhat közvetlenül a VM-en vagy egy konténerben is (nehezített opcionális feladat). Pár javasolt eszköz, amivel biztos megoldható a feladat (a lista messze nem teljes, más is választható):
 - `OpenVPN`
 - `WireGuard`

### 3. Feladat - DNS biztonság

A szolgáltatást DNS-en keresztül távolról is elérhetővé kell tenni a könnyebb használat érdekében. Ehhez az első részben használt átmeneti host fájl alapú megoldást le kell cserélni. A feladat megoldása több módon is elfogadható (saját laptop publikus címmel, cloud alapú megoldás, például BME cloud vagy kereskedelmi cloud megoldások). A megoldásnak legalább a félév végéig elérhetőnek kell lennie. A DNS rekord lehet saját domainben vagy (ingyenes) dinamikus DNS szolgáltatónál is. Amennyiben a DNS szolgáltató támogatja az ACME protokollt (például Let's encrypt), akkor az önaláírt tanúsítvány cseréje is megoldható széles körben elfogadott megoldásra. Amennyiben ez DNS alapon nem megoldható, akkor egyéb módon készítsen széles körben elfogadott tanúsítványt a szolgáltatáshoz. Amennyiben a szolgáltató támogatja a DNSsec-et, akkor az is alkalmazandó. Az utóbbi két szolgáltatást nyújtó szolgáltatók preferáltak a feladat végrehajtása során.

Az ebben a feladatban vázolt problémára sokféle szolgáltatás használható, például: https://desec.io/ Amennyiben egy olyat választ, ami nem támogat minden részfeladatot, akkor indokolja döntését.

Tipp: amennyiben olyan környezetben futtatja a szolgáltatást, ahol a 443-as portot nem tudja használni HTTPS-re (például BME Cloud), akkor a DNS-en belül a relatíve új HTTPS rekord típus 'port' SvcParamKey lehet a megoldás. Ezzel a rekord típussal megmondható egy böngészőnek, hogy milyen paramétereket használjon a HTTPS kapcsolat felépítése közben, így gyorsítva és könnyebbé téve a kapcsolódást. Részletek: https://datatracker.ietf.org/doc/rfc9460/

Összefoglalva, ebben a részfeladatban a következőket kell megoldani:
- publikus DNS bejegyzés a szolgáltatásra
- önaláírt tanúsítvány cseréje széles körben elfogadott tanúsítványra
- DNS rekordok védelme DNSSEC-el (ez megfelelő indoklás mellett elhagyható)
- tesztelje a megoldását

### 4. Feladat - Operációs rendszer 

Az alkalmazást futtató VM operációs rendszerét is meg kell erősíteni. A következő feladatokat kell minimum elvégezni egy elfogadható megoldáshoz:
 - az SSH szolgáltatás beállításai biztonságosak
 - root jogosultsághoz MFA szükséges (legalább két faktor, a következők viszonylag könnyen megvalósíthatóak: jelszó/kulcs (kizárólag jelszó+kulcs nem elég), TOTP, egyszerhasználatos tokenek)
 - a webes alkalmazás futtatásához szükséges fájlok és volume-okon lévő jogosultságok legyenek minimálisak
 - alkalmazzon valamilyen egyéb szabadon választott módszert az operációs rendszer megerősítéséhez
 - tesztelje a beállításai működőképességét

### 5. Feladat - Behatolásdetektálás

A legjobb beállítások mellett is előfordulhat, hogy kompromitálódik a futtató VM. Oldja meg, hogy erről lehetőleg tudomást lehessen szerezni.

A feladat megoldása során az alábbi részfeladatokat kell megoldani:
 - telepítsen általános hálózat alapú IDS-t (opcionálisan hoszt védelmet is beállíthat)
 - az IDS használhat ingyenes szabályhalmazokat
 - készítsen el 1-2 az alkalmazáshoz kapcsolódó saját szabályt
 - tesztelje, hogy az általános szabályok közül egy szabadon választott és a saját szabályok is riasztanak támadás esetén (a tesztelés során kifejezetten ügyeljen, hogy csak a saját rendszerét tesztelje, más rendszerének a tesztelése BTK-ba ütköző cselekmény is lehet)

A feladat megoldása során bármilyen széles körben alkalmazott, a specifikációnak megfelelő IDS megoldás elfogadott. Pár javasolt eszköz, amivel biztos megoldható a feladat (a lista messze nem teljes, más is választható):
 - `Snort`
 - `Suricata`
 - `Zeek`

## Befejezés

A feladatok Moodle-ön való beadása a megfelelő commitra mutató link beadását jelenti. A második rész beadásakor az élő rendszerre mutató linket is be kell adnia, aminek működnie kell a bemutató végéig. A házi feladat bemutatójára nem kell külön készülnie, elég ha átnézi a saját dokumentációját.

### Határidők

|                   | 1. rész      | 2. rész.     |
| ----------------- | ------------ | ------------ |
| Beadási határidő  | 7. hét vége  | 12. hét vége |
| Késedelmes beadás | 13. hét vége | 13. hét vége |
| Bemutatás         | 14. hét vége | 14. hét vége |

Minden, a 7. hét végéig leadott feladatmegoldással kapcsolatban GitLab Issue-k formájában adunk visszajelzéseket, amik alapján van lehetőség kijavítani az esetleges hibákat a 12. hét végéig.

Késedelmes beadás esetén a végső pontszámból 15% kerül levonásra.

Az X. hét vége az adott hét vasárnap este 23:59-et jelent.