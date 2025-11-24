## Első házi

### Step 0:

- Debian telepítése Dockerrel, gittel és pythonnal
- Git repository klónozása

### Task 1: Konténerizáció

#### Trivy-vel image ellenörzés:

- python:3.12-slim-bookworm → 35
- python:3.12-alpine → 1
- gcr.io/distroless/python3-debian12 → 50

Mivel az alpineon volt a legkevesebb sebezhetőség, így ezt választottam, azonban mivel végül kizárólag a slim-bookworm-on működött a "psycopg2-binary" csomag, így végül mégis erre esett a választásom.

#### Dockerfile:

Az elvárások miatt 2 image-t csináltam, az egyikben telepítem a környezetet, így a végső image nem módosítja a saját fájlait.
A második image-be átmásolom az elsőben létrehozott környezetet, majd létrehozok egy jogosultságok nélküli usert, ami futtatni fogja.
Emellett szintén a psycopg2-binary miatt szükséges volt a libpq5 telepítése mind a kettő konténerbe, azonban ezt az elejére tettem, így ki tudja szolgálni cacheből az első build után.

Így az összes követelmény teljesülni fog.

Az `/api/health` endpoint válaszolt a docker run futtatása után.

### Task 2: Adatbázisok

#### Trivy-vel image ellenörzés:

##### Postgres:

- postgres:alpine: 0 sebezhetőség
- postgres:latest: 1 high és 4 medium sebezhetőség
- postgres:15-bookworm: 35 sebezhetőség, amiből 2 kritikus0

Mivel az alpine-ban nincs sebezhetőség, így ezt választottam.

##### Redis:

- redis:latest: 18 sebezhetőség, amiből 1 kritikus
- redis:alpine: 0 sebezhetőség
- redis:7-alpine: 62 sebezhetpség, amiből 3 kritikus

Mivel itt is volt olyan amiben nem volt sebezhetőség, így azt választottam.

#### Docker-compose:

##### Postgres:

- DB és USER .env-ből, azonban a password secretből, így biztonságosabbá téve a jelszókezelést
- Volume hozzáadása, hogy az adat perzisztens legyen
- Healthcheck hozzáadása, hogy a backend csak akkor induljon, ha működik is a postgres
- scram-sha-256 használata


##### Redis:

- Jelszó secretből
- volume a perzisztens adat tároláshoz
- Healthcheck a biztonságos backend induláshoz

##### Backend:

- Mivel a jelszavak nem .env-ben vannak, így entrypoint.sh létrehozása ami a file-ból futásidőben .env lesz
- Akkor indul csak, ha a DB és a cache is nem csak fut, hanem a healthcheck is lefut
- A dockerfile-ban módosítás az entrypoint.sh miatt

**FONTOS:**

- Futtatás előtt szükséges a `.env.example` alapján `.env` file létrehozása
- Futttatás előtt szükséges `secrets` mappa létrehozása és bele egy `postgres_password` file, aminek egyetlen sora a postgres jelszó és egy `redis_password` file, aminek egyetlen sora a redis jelszó

### Task 3: Reverse proxy

Mivel erre a feladatra egy nginx tökéletesen megfelelő, így azt használtam.

#### Trivy-vel image ellenörzés:

- nginx:latest: 11 medium és 1 high sebezhetőség
- nginx:alpine: 1 kritikus sebezhetőség
- nginx:1.26: 90 sebezhetőség

Ezek alapján az alpine-t választottam, mert igaz, hogy 1 kritikus hibája van, de kevésbé ítéltem rossznak, mint a 12 hibát.

#### Előkészületek:

- A host gépen létrehoztam egy kulcspárt, valamint felvettem a megfelelő domaint a hostok közé
- A backend-en kivettem az 5000-es port kinyitását és beletettem egy healthchecket

#### Nginx konfiguráció:

- Kinyitottam a 80-as és a 443-as portot
- Beraktam több readonly volume-ot:
   - a frontent mappát
   - egy alap konfigurációt, mely tartalmazza:
      - A 80-as port átirányítását a 443-asra
      - SSL kulcs használatát
      - httpasswd elérését
      - backend elérhetőségét
   - A kulcspárt
   - A httpasswd filet
- Emellett ennél is beraktam, hogy csak healthy backend esetén induljon el

### Task 4: Hálózati szeparáció

Ehhez a feladathoz betettem a docker compose-ba network-öket.
A `frontend_net` hálózaton csak a backend és az nginx, a `backend_db_net` hálózaton csak a backend és a postgres, míg a `backend_cache_net` hálózaton csak a backend és a redis van. Emellett mivel kifelé csak az nginx-nek vannak engedve portjai, így kintről egyik sem érhető el.
Így elértem azt, hogy minden komponens csak a lehető legkevesebb másik komponenst érje el.

Emellett így is elérhető maradt az oldal, azaz nem okozott fennakadást.

### Hálózati szeparáció ellenőrzése - ÚJ

A szeparáció helyességét úgy ellenőriztem, hogy beléptem az egyes konténerekbe, és megpróbáltam megpingelni (elérni) a többi szolgáltatást. Az elvárt működés az, hogy csak a saját hálózatukon lévő szolgáltatásokat lássák ("Ping OK"), az idegeneket pedig ne tudják feloldani ("Bad address" vagy "Name or service not known").

#### 1. Teszt: Nginx (Reverse Proxy) izolációja

```sh
docker exec -it net-sec-homework-2025-nginx-1 sh

# Ping a Backend felé -> SIKER (Elvárt)
ping -c 2 backend

# Ping a Redis felé -> HIBA (Elvárt - Nem látja)
ping -c 2 redis

# Ping a Postgres felé -> HIBA (Elvárt - Nem látja)
ping -c 2 postgres
```

A tesztek az elvártak szerint mentek, azaz az nginx csak a backendet tudta pingelni.

#### 2. Teszt: Adatbázisok szeparációja

```sh
docker exec -it net-sec-homework-2025-postgres-1 sh

# Ping a Redis felé -> HIBA (Elvárt - Külön hálózat)
ping redis
```

A teszt alapján a postgres nem érte el a redist.
