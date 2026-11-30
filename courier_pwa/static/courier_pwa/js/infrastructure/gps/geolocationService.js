// Infrastructure: Browser Geolocation API (PWA_SPEC.md 6. pont).
// Kezeli az engedélykérést, a hozzáférési hibákat és a pontatlan/hiányzó pozíciót.

/** @typedef {{lat:number, lng:number, accuracy:number, timestamp:number}} Fix */

export const GpsStatus = Object.freeze({
  IDLE: "idle",
  WAITING: "waiting",       // engedélyezve, még nincs pozíció
  OK: "ok",
  INACCURATE: "inaccurate", // van pozíció, de pontatlan
  DENIED: "denied",
  UNAVAILABLE: "unavailable",
  TIMEOUT: "timeout",
  UNSUPPORTED: "unsupported",
});

export const ACCURACY_LIMIT_M = 100;

let watchId = null;
let last = null;
let status = GpsStatus.IDLE;
const listeners = new Set();

function setStatus(next) {
  if (next === status) return;
  status = next;
  emit();
}
function emit() { listeners.forEach((fn) => fn({ status, fix: last })); }

export const geolocation = {
  get status() { return status; },
  get fix() { return last; },

  subscribe(fn) { listeners.add(fn); return () => listeners.delete(fn); },

  start() {
    if (watchId != null) return;
    if (!("geolocation" in navigator)) { setStatus(GpsStatus.UNSUPPORTED); return; }
    setStatus(GpsStatus.WAITING);
    watchId = navigator.geolocation.watchPosition(
      (pos) => {
        last = { lat: pos.coords.latitude, lng: pos.coords.longitude, accuracy: pos.coords.accuracy, timestamp: pos.timestamp };
        status = pos.coords.accuracy > ACCURACY_LIMIT_M ? GpsStatus.INACCURATE : GpsStatus.OK;
        emit();
      },
      (err) => {
        setStatus(err.code === 1 ? GpsStatus.DENIED : err.code === 3 ? GpsStatus.TIMEOUT : GpsStatus.UNAVAILABLE);
      },
      { enableHighAccuracy: true, maximumAge: 2000, timeout: 15000 },
    );
  },

  stop() {
    if (watchId != null) navigator.geolocation.clearWatch(watchId);
    watchId = null;
    status = GpsStatus.IDLE;
    emit();
  },
};

export const GPS_MESSAGES = {
  [GpsStatus.DENIED]: "A helymeghatározás tiltva van. Engedélyezd a böngésző beállításaiban.",
  [GpsStatus.UNAVAILABLE]: "A pozíciód jelenleg nem állapítható meg.",
  [GpsStatus.TIMEOUT]: "A pozíció lekérése időtúllépés miatt nem sikerült.",
  [GpsStatus.UNSUPPORTED]: "Ez az eszköz nem támogatja a helymeghatározást.",
  [GpsStatus.INACCURATE]: "A GPS-pozíció pontatlan.",
};
