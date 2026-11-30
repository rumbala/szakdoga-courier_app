// Infrastructure: kliensoldali alkalmazásbeállítások (nem érzékeny adat).
// Ugyanazt a kulcsot használja, mint a theme-init.js.
const KEY = "courier.settings";

export const DEFAULT_SETTINGS = Object.freeze({
  theme: "system",          // "system" | "light" | "dark"
  weekStart: "monday",      // "monday" | "sunday" | "saturday"
  navApp: "google",         // "google" | "waze" | "apple"
  navMode: "car",           // "car" | "bicycle" | "walk"
  requireItemCheck: false,  // true: a "kész" gomb csak az összes tétel pipálása után aktív
});

function read() {
  try {
    const raw = localStorage.getItem(KEY);
    return raw ? JSON.parse(raw) : {};
  } catch (err) {
    return {}; // tiltott/hibás tárolás: alapértékekkel dolgozunk
  }
}

export function getSettings() {
  return { ...DEFAULT_SETTINGS, ...read() };
}

export function updateSettings(patch) {
  const next = { ...read(), ...patch };
  try {
    localStorage.setItem(KEY, JSON.stringify(next));
  } catch (err) {
    /* nem sikerült menteni: a beállítás csak az aktuális munkamenetre él */
  }
  return { ...DEFAULT_SETTINGS, ...next };
}

/** A téma érvényesítése a <html> elemen ("system" = nincs attribútum). */
export function applyTheme(theme = getSettings().theme) {
  const root = document.documentElement;
  if (theme === "light" || theme === "dark") root.setAttribute("data-theme", theme);
  else root.removeAttribute("data-theme");
}
