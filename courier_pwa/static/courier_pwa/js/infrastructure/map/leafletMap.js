// Infrastructure: Leaflet-térkép (a vendor/leaflet/leaflet.js globális `L`-t ad).
// Egyetlen példány él a bejelentkezett shellben, a képernyőváltásokon át is.
import { TILE_URL, TILE_ATTRIBUTION, DEFAULT_MAP_CENTER } from "../../domain/contracts.js";

const pin = (cls, text) => window.L.divIcon({
  className: "",
  html: `<div class="map-pin ${cls}"><span>${text}</span></div>`,
  iconSize: [34, 42],
  iconAnchor: [17, 40],
});

export function createMap(container) {
  const L = window.L;
  if (!L) throw new Error("A Leaflet nem töltődött be.");

  const map = L.map(container, { zoomControl: false, attributionControl: false }).setView(DEFAULT_MAP_CENTER, 14);
  // Az attribúció (OSM-feltétel) felül jelenik meg, hogy az alsó panel ne takarja el.
  L.control.attribution({ position: "topright", prefix: false }).addTo(map);
  L.tileLayer(TILE_URL, { maxZoom: 19, attribution: TILE_ATTRIBUTION }).addTo(map);

  let courier = null;      // { marker, circle }
  let taskLayer = null;    // markerek + útvonal
  let zonesLayer = null;
  let centeredOnce = false;

  return {
    /** A futár aktuális pozíciója (kék pont + pontossági kör). */
    setCourier({ lat, lng, accuracy }) {
      if (!courier) {
        courier = {
          marker: L.marker([lat, lng], {
            icon: L.divIcon({ className: "", html: '<div class="map-me"></div>', iconSize: [20, 20], iconAnchor: [10, 10] }),
            interactive: false, keyboard: false, zIndexOffset: 1000,
          }).addTo(map),
          circle: L.circle([lat, lng], { radius: accuracy || 0, weight: 1, color: "#1a5fd0", fillOpacity: 0.1, interactive: false }).addTo(map),
        };
      } else {
        courier.marker.setLatLng([lat, lng]);
        courier.circle.setLatLng([lat, lng]).setRadius(accuracy || 0);
      }
      if (!centeredOnce) { centeredOnce = true; map.setView([lat, lng], 15); }
    },
    centerOnCourier() { if (courier) map.setView(courier.marker.getLatLng(), Math.max(map.getZoom(), 15)); },

    /** Feladat megjelenítése: felvételi (F) és leadási (L) pont + opcionális útvonal. */
    showTask({ pickup, dropoff, route }) {
      this.clearTask();
      taskLayer = L.featureGroup().addTo(map);
      if (route?.length) L.polyline(route, { color: "#1b4de0", weight: 6, opacity: 0.9 }).addTo(taskLayer);
      if (pickup?.latitude != null) L.marker([pickup.latitude, pickup.longitude], { icon: pin("map-pin--pickup", "F"), title: "Felvétel" }).addTo(taskLayer);
      if (dropoff?.latitude != null) L.marker([dropoff.latitude, dropoff.longitude], { icon: pin("map-pin--dropoff", "L"), title: "Leadás" }).addTo(taskLayer);
      const b = taskLayer.getBounds();
      if (b.isValid()) map.fitBounds(b, { paddingTopLeft: [40, 90], paddingBottomRight: [40, 280], maxZoom: 16 });
    },
    clearTask() { if (taskLayer) { taskLayer.remove(); taskLayer = null; } },

    /** Zónák (GeoJSON FeatureCollection). */
    showZones(geojson) {
      this.clearZones();
      zonesLayer = L.geoJSON(geojson, {
        style: { color: "#f52828", weight: 2, fillOpacity: 0.12 },
        onEachFeature: (f, layer) => { const n = f?.properties?.name; if (n) layer.bindTooltip(String(n)); },
      }).addTo(map);
      const b = zonesLayer.getBounds();
      if (b.isValid()) map.fitBounds(b, { padding: [30, 30] });
    },
    clearZones() { if (zonesLayer) { zonesLayer.remove(); zonesLayer = null; } },

    invalidate() { map.invalidateSize(); },
    raw: map,
  };
}
