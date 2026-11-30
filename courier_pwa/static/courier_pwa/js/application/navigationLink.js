// Application: külső navigációs alkalmazás megnyitása a beállítások szerint (kliensoldali funkció).
import { getSettings } from "../infrastructure/storage/settingsStore.js";

export function navigationUrl({ latitude, longitude }) {
  const { navApp, navMode } = getSettings();
  const dest = `${latitude},${longitude}`;
  if (navApp === "waze") return `https://waze.com/ul?ll=${dest}&navigate=yes`;
  if (navApp === "apple") return `https://maps.apple.com/?daddr=${dest}&dirflg=${navMode === "walk" ? "w" : "d"}`;
  const mode = navMode === "bicycle" ? "bicycling" : navMode === "walk" ? "walking" : "driving";
  return `https://www.google.com/maps/dir/?api=1&destination=${dest}&travelmode=${mode}`;
}
