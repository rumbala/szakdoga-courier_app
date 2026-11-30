// Application: a pozíció 3 másodpercenkénti küldése (HTTP POST, nincs WebSocket).
// Hibatűrés: nincs korlátlan újrapróbálkozás – sikertelen küldés után a következő időzítésre
// várunk, tartós hibánál pedig ritkítjuk a kísérleteket.
import { POSITION_INTERVAL_MS } from "../domain/contracts.js";
import { sendPosition } from "../infrastructure/api/courierApi.js";
import { geolocation } from "../infrastructure/gps/geolocationService.js";
import { isOnline } from "../infrastructure/network/connectivity.js";
import { createStore } from "./store.js";

const MAX_FIX_AGE_MS = 30000;   // ennél régebbi pozíciót nem küldünk
const FAILURES_BEFORE_BACKOFF = 5;
const BACKOFF_EVERY_N_TICKS = 5;

export const reporterStatus = createStore({ state: "idle", lastSentAt: null, failures: 0 });
// state: idle | ok | no-fix | offline | failing

let timer = null;
let inFlight = false;
let ticks = 0;

async function tick() {
  if (document.hidden) return;                       // háttérben nem küldünk
  const { failures } = reporterStatus.get();
  if (failures >= FAILURES_BEFORE_BACKOFF && ++ticks % BACKOFF_EVERY_N_TICKS !== 0) return;
  if (!isOnline()) return reporterStatus.set({ state: "offline" });
  const fix = geolocation.fix;
  if (!fix || Date.now() - fix.timestamp > MAX_FIX_AGE_MS) return reporterStatus.set({ state: "no-fix" });
  if (inFlight) return;                              // az előző kérés még fut
  inFlight = true;
  try {
    await sendPosition(fix);
    reporterStatus.set({ state: "ok", lastSentAt: Date.now(), failures: 0 });
  } catch (err) {
    reporterStatus.set((s) => ({ ...s, state: "failing", failures: s.failures + 1 }));
  } finally {
    inFlight = false;
  }
}

export function startPositionReporter() {
  if (timer) return;
  timer = setInterval(tick, POSITION_INTERVAL_MS);
}

export function stopPositionReporter() {
  clearInterval(timer);
  timer = null;
  reporterStatus.set({ state: "idle", failures: 0 });
}
