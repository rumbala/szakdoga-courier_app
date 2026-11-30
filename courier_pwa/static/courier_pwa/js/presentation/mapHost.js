// Presentation: az egyetlen Leaflet-térképpéldány tárolója. Ha a Leaflet nem tölthető be,
// no-op térkép áll rendelkezésre, így a többi funkció (feladatkezelés) tovább működik.
import { createMap } from "../infrastructure/map/leafletMap.js";

const NOOP = {
  setCourier() {}, centerOnCourier() {}, showTask() {}, clearTask() {}, showZones() {}, clearZones() {}, invalidate() {}, raw: null,
};
let instance = NOOP;

export function initMap(container) {
  try { instance = createMap(container); } catch (err) { console.error("[térkép]", err); instance = NOOP; }
  return instance;
}
export const getMap = () => instance;
