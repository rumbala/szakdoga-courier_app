# courier_pwa – Futár PWA frontend (Django Templates + vanilla JS)

## Integráció a meglévő Django-projektbe
1. Másold a `courier_pwa/` mappát a projekt gyökerébe (a `manage.py` mellé).
2. `settings.py`:
   ```python
   INSTALLED_APPS += ["courier_pwa"]          # + "django.contrib.staticfiles", ha még nincs
   STATIC_URL = "/static/"
   # opcionális: a Service Worker gyorsítótárának érvénytelenítéséhez
   # COURIER_PWA_CACHE_VERSION = "v2"
   ```
   A `TEMPLATES` beállításban `APP_DIRS: True` kell.
3. A gyökér `urls.py`-ban (az `api/` útvonalak MELLÉ, ne alá):
   ```python
   path("", include("courier_pwa.urls")),
   ```
   Ha a projektben már van `""` vagy `app/` útvonal, ütközhet – ilyenkor jelezd.
4. Indítás: `python manage.py runserver`, majd böngészőben: `http://localhost:8000/`
   (a Service Worker és a Geolocation csak HTTPS-en vagy `localhost`-on működik).
5. Éles környezetben `collectstatic` kell; `ManifestStaticFilesStorage` esetén is működik.

## Beállítások (opcionális)
```python
COURIER_PWA_CACHE_VERSION = "v2"           # SW-gyorsítótár érvénytelenítése
COURIER_PWA_VAPID_PUBLIC_KEY = "B..."      # Web Push VAPID PUBLIKUS kulcs (a privát kulcs csak a backendnél)
```

## Backend-egyeztetés: `static/courier_pwa/js/domain/contracts.js`
Minden végpont, JSON-mezőnév és konstans itt van egy helyen, jelölve: [DOKUMENTÁLT] / [TERVEZETT] / [KITALÁLT].
A [KITALÁLT] és [TERVEZETT] elemeket (mezőnevek, `courier/availability/`, `courier/push/subscribe/`, pénzügy, statisztika,
terület, zóna stb.) a backenddel egyeztetni kell. Kapcsolók: `AVAILABILITY_API_ENABLED`, `OFFER_POLL_INTERVAL_MS`,
`SUPPORT_PHONE`, `POLYLINE_PRECISION`, `TILE_URL`.

## Felépítés
- `views.py`, `urls.py` – shellek (`/` belépés, `/app/` alkalmazás), `/offline/`, `/sw.js`, `/manifest.webmanifest`
- `templates/courier_pwa/` – csak HTML-vázak; a képernyőket a JS-router rendereli
- `static/courier_pwa/js/`
  - `domain/` – szerződések (contracts), feladattípusok
  - `application/` – munkamenet, auth, elérhetőség, feladatállapot, pozíciójelentő, formázók
  - `infrastructure/` – api (httpClient, mapperek), gps, map (Leaflet, polyline), push, storage, network, pwa
  - `presentation/` – router, komponensek, `views/auth/*`, `views/app/*`
- `static/courier_pwa/vendor/leaflet/` – saját Leaflet 1.9.4 példány; `icons/` – ikonok
- A Service Worker előtöltési listája automatikus (css/js/icons/vendor).

## Kipróbálás
- `/` belépés (2FA), regisztráció; `/app/` főképernyő, menü, feladatfolyam.
- Offline: DevTools → Network → Offline, frissítés: a váz és az aktív feladat helyből betölt.
- Téma és egyéb beállítások: Menü → Beállítások.

## Ismert korlátok
- Háttérben a GPS-küldés böngészőfüggően leállhat (Wake Lock nincs, demó).
- Az aktív feladat adatai (köztük vevőadat) `localStorage`-ban vannak; teljesítéskor/kijelentkezéskor törlődnek.
- A refresh token `localStorage`-ban van (7 nap), az access token csak memóriában.
- iOS-en Web Push csak a kezdőképernyőre telepített PWA-ban működik.
