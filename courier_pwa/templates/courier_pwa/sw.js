{% autoescape off %}/*
 * Service Worker – Futár PWA
 *
 * Szabályok (PWA_SPEC.md 4–5. pont):
 *  - /api/ kéréseket SOHA nem gyorsítótárazzuk és nem kezeljük (mindig hálózat).
 *  - Statikus fájlok: előre gyorsítótárazva; kiszolgálás gyorsítótárból,
 *    közben háttérben frissítés (DEBUG módban: előbb hálózat).
 *  - Oldalnavigáció: előbb hálózat, hiba esetén a gyorsítótárazott váz,
 *    végső esetben az /offline/ oldal. A vázak nem tartalmaznak felhasználói adatot.
 *  - Nincs offline műveletsor.
 *  - Web Push: a push csak az ÚJ FELADAT TÉNYÉT jelzi; a részletek hitelesített API-hívással jönnek.
 */

const CONFIG = {{ config_json }};
const CACHE = "courier-pwa-" + CONFIG.cacheVersion;

self.addEventListener("install", (event) => {
  event.waitUntil(
    caches
      .open(CACHE)
      // cache: "reload" – a böngésző HTTP-gyorsítótárát megkerüljük előtöltéskor
      .then((cache) =>
        Promise.all(
          CONFIG.precache.map((url) =>
            cache.add(new Request(url, { cache: "reload" })).catch(() => null)
          )
        )
      )
      .then(() => self.skipWaiting())
  );
});

self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches
      .keys()
      .then((keys) =>
        Promise.all(
          keys
            .filter((k) => k.startsWith("courier-pwa-") && k !== CACHE)
            .map((k) => caches.delete(k))
        )
      )
      .then(() => self.clients.claim())
  );
});

self.addEventListener("fetch", (event) => {
  const request = event.request;
  if (request.method !== "GET") return;

  const url = new URL(request.url);
  if (url.origin !== self.location.origin) return; // külső (pl. OSM csempe): nem kezeljük
  if (url.pathname.startsWith("/api/")) return; // API: sosem gyorsítótárazzuk

  if (request.mode === "navigate") {
    event.respondWith(handleNavigation(request, url));
    return;
  }
  if (url.pathname.startsWith(CONFIG.staticPrefix)) {
    event.respondWith(CONFIG.debug ? networkFirst(request) : staleWhileRevalidate(request));
  }
});

async function handleNavigation(request, url) {
  try {
    const response = await fetch(request);
    // Csak a két shell oldalt tároljuk el a későbbi offline induláshoz.
    if (response.ok && (url.pathname === "/app/" || url.pathname === "/")) {
      const cache = await caches.open(CACHE);
      cache.put(request, response.clone());
    }
    return response;
  } catch (err) {
    const cache = await caches.open(CACHE);
    return (
      (await cache.match(request)) ||
      (url.pathname === "/" ? await cache.match("/app/") : null) ||
      (await cache.match("/offline/")) ||
      Response.error()
    );
  }
}

async function staleWhileRevalidate(request) {
  const cache = await caches.open(CACHE);
  const cached = await cache.match(request);
  const refresh = fetch(request)
    .then((response) => {
      if (response.ok) cache.put(request, response.clone());
      return response;
    })
    .catch(() => null);
  return cached || (await refresh) || Response.error();
}

async function networkFirst(request) {
  const cache = await caches.open(CACHE);
  try {
    const response = await fetch(request);
    if (response.ok) cache.put(request, response.clone());
    return response;
  } catch (err) {
    return (await cache.match(request)) || Response.error();
  }
}

// ---------------------------------------------------------------- Web Push
self.addEventListener("push", (event) => {
  let data = {};
  try { data = event.data ? event.data.json() : {}; } catch (e) { /* nem JSON payload */ }
  event.waitUntil(
    (async () => {
      const windows = await self.clients.matchAll({ type: "window", includeUncontrolled: true });
      windows.forEach((c) => c.postMessage({ type: "new-task" })); // az app lekéri az ajánlatot az API-ból
      if (windows.some((c) => c.visibilityState === "visible")) return; // előtérben az app maga jelez
      await self.registration.showNotification(data.title || "Új feladat érkezett", {
        body: data.body || "Nyisd meg az alkalmazást a feladat megtekintéséhez.",
        icon: CONFIG.iconUrl,
        badge: CONFIG.iconUrl,
        tag: "new-task",
        renotify: true,
        data: { url: "/app/" },
      });
    })()
  );
});

self.addEventListener("notificationclick", (event) => {
  event.notification.close();
  const target = (event.notification.data && event.notification.data.url) || "/app/";
  event.waitUntil(
    (async () => {
      const windows = await self.clients.matchAll({ type: "window", includeUncontrolled: true });
      const existing = windows.find((c) => new URL(c.url).pathname.startsWith("/app/"));
      if (existing) {
        await existing.focus();
        existing.postMessage({ type: "new-task" });
      } else {
        await self.clients.openWindow(target);
      }
    })()
  );
});
{% endautoescape %}
