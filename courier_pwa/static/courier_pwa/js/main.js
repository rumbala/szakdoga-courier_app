// Belépési pont (ES modul). Itt csak az összekötés történik, logika nincs.
import { applyTheme } from "./infrastructure/storage/settingsStore.js";
import { registerServiceWorker } from "./infrastructure/pwa/serviceWorker.js";
import { isOnline, onConnectivityChange } from "./infrastructure/network/connectivity.js";
import { showBanner, hideBanner } from "./presentation/components/banner.js";

const OFFLINE_ID = "connectivity";
const OFFLINE_TEXT = "Nincs internetkapcsolat. Csak a korábban betöltött adatok láthatók.";
const BACK_ONLINE_TEXT = "A kapcsolat helyreállt.";
let hideTimer = null;

function renderConnectivity(online, { initial = false } = {}) {
  clearTimeout(hideTimer);
  if (!online) {
    showBanner(OFFLINE_ID, OFFLINE_TEXT, "offline");
  } else if (initial) {
    hideBanner(OFFLINE_ID);
  } else {
    showBanner(OFFLINE_ID, BACK_ONLINE_TEXT, "online");
    hideTimer = setTimeout(() => hideBanner(OFFLINE_ID), 3000);
  }
}

applyTheme();
renderConnectivity(isOnline(), { initial: true });
onConnectivityChange((online) => renderConnectivity(online));
registerServiceWorker();

// A shellnek megfelelő alkalmazás indítása (külön modul, hogy a másik shell kódját ne töltsük be).
const shell = document.getElementById("screen")?.dataset.shell;
if (shell === "auth") {
  import("./presentation/authApp.js").then((m) => m.startAuthApp());
} else if (shell === "app") {
  import("./presentation/courierApp.js").then((m) => m.startCourierApp());
}
