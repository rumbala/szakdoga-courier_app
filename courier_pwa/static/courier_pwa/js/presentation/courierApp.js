// Presentation: a bejelentkezett shell (app.html) belépési pontja.
// Itt áll össze: munkamenet-visszaállítás, térkép, GPS-küldés, oldalmenü, router.
import { createRouter } from "./router.js";
import { h } from "./dom.js";
import { initMap, getMap } from "./mapHost.js";
import { createDrawer } from "./components/drawer.js";
import { showBanner, hideBanner } from "./components/banner.js";
import { showToast } from "./components/toast.js";
import { restoreSession } from "../application/session.js";
import { profileState } from "../application/profileState.js";
import { taskState } from "../application/taskState.js";
import { startPositionReporter, reporterStatus } from "../application/positionReporter.js";
import { geolocation, GpsStatus, GPS_MESSAGES } from "../infrastructure/gps/geolocationService.js";
import { isOnline, onConnectivityChange } from "../infrastructure/network/connectivity.js";
import { SESSION_EXPIRED_EVENT } from "../infrastructure/api/httpClient.js";
import { getPushState, enablePush, PushState } from "../infrastructure/push/pushService.js";
import { OFFER_POLL_INTERVAL_MS } from "../domain/contracts.js";
import { homeScreen } from "./views/app/home.js";
import { offerScreen } from "./views/app/offer.js";
import { panelRoutes } from "./views/app/panels.js";

export const NEW_TASK_SIGNAL = "courier:new-task-signal"; // a push értesítés (vagy időzítő) jelzi az új feladatot

export async function startCourierApp() {
  const outlet = document.getElementById("screen");

  const session = await restoreSession();
  if (session === "anonymous") { location.replace("/"); return; }
  window.addEventListener(SESSION_EXPIRED_EVENT, () => { taskState.reset(); location.replace("/"); });

  // ---- Térkép (egy példány, a képernyőváltásokon át él)
  const mapEl = document.getElementById("map-layer");
  const map = initMap(mapEl);

  // ---- GPS + pozícióküldés (az alkalmazás használata közben)
  geolocation.subscribe(({ status, fix }) => {
    if (fix) map.setCourier(fix);
    if (status === GpsStatus.DENIED || status === GpsStatus.UNAVAILABLE || status === GpsStatus.UNSUPPORTED || status === GpsStatus.TIMEOUT || status === GpsStatus.INACCURATE) {
      showBanner("gps", GPS_MESSAGES[status], "offline");
    } else hideBanner("gps");
  });
  geolocation.start();
  startPositionReporter();
  reporterStatus.subscribe((s) => {
    if (s.state === "failing" && s.failures === 5) showToast("A pozíció küldése nem sikerül.", { kind: "error" });
  });

  // ---- Router és oldalmenü
  const router = createRouter({
    outlet,
    notFoundPath: "/",
    routes: [
      { path: "/", map: true, render: () => homeScreen(router) },
      { path: "/offer", map: true, render: () => offerScreen(router) },
      ...panelRoutes(() => router), // a router a létrehozás után érhető el, ezért lusta átadás
    ],
    onRoute: (route) => {
      const isMap = !!route.map;
      document.body.classList.toggle("map-hidden", !isMap);
      outlet.classList.toggle("screen--map", isMap);
      menuBtn.hidden = !isMap || route.menu === false;
      if (isMap) setTimeout(() => getMap().invalidate(), 0);
    },
  });

  const drawer = createDrawer({ router });
  const menuBtn = h("button", { type: "button", class: "menu-btn", "aria-label": "Menü megnyitása", "aria-controls": "drawer-panel", onclick: () => drawer.open() },
    h("span", {}), h("span", {}), h("span", {}));
  const locateBtn = h("button", { type: "button", class: "locate-btn", "aria-label": "Saját pozíció", onclick: () => getMap().centerOnCourier() }, "◎");
  document.body.append(menuBtn, locateBtn, drawer.el);
  locateBtn.hidden = false;

// ---- Új feladat jelzése → ajánlat lekérése

  let offerFetching = false;

  const fetchOffer = async () => {
    if (offerFetching || document.hidden || !isOnline()) return;

    offerFetching = true;

    try {
      await taskState.refreshOffered();
    } catch (error) {
      console.error("[Offer] Lekérdezési hiba:", error);
    } finally {
      offerFetching = false;
    }
  };

  // Push vagy más új feladat jelzése
  window.addEventListener(NEW_TASK_SIGNAL, fetchOffer);

  navigator.serviceWorker?.addEventListener("message", (event) => {
    if (event.data?.type === "new-task") {
      fetchOffer();
    }
  });

  // Visszatérés az alkalmazásba
  document.addEventListener("visibilitychange", () => {
    if (!document.hidden) fetchOffer();
  });

  // Internetkapcsolat visszatérése
  onConnectivityChange((online) => {
    if (online) {
      fetchOffer();
      profileState.load().catch(() => {});
    }
  });

  // Időszakos lekérdezés
  if (OFFER_POLL_INTERVAL_MS > 0) {
    setInterval(fetchOffer, OFFER_POLL_INTERVAL_MS);
  }
  taskState.subscribe((s) => {
    if (s.offered && !s.active && location.hash !== "#/offer") router.navigate("/offer");
  });

  profileState.load().catch(() => { /* a menü név nélkül is használható */ });
  // Ha az értesítés már engedélyezett, de nincs feliratkozás (pl. törölt adatok), csendben újra feliratkozunk.
  getPushState().then((st) => {
  if (
    st === PushState.GRANTED_NO_SUB ||
    st === PushState.SUBSCRIBED
  ) {
    enablePush().catch((error) => {
      console.error("[Push] Subscription szinkronizálási hiba:", error);
    });
  }
}).catch(() => {});
  router.start();
  fetchOffer();
  setTimeout(async () => {
    await taskState.restore();
  }, 5000);
}
