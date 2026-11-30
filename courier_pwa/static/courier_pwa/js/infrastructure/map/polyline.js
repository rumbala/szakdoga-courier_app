// Infrastructure: Google Encoded Polyline dekódolása (API_SPEC.md: route_geometry).
// Visszatérés: [[lat, lng], ...]
export function decodePolyline(encoded, precision = 5) {
  if (typeof encoded !== "string" || !encoded) return [];
  const factor = Math.pow(10, precision);
  const points = [];
  let index = 0, lat = 0, lng = 0;
  while (index < encoded.length) {
    for (const axis of [0, 1]) {
      let result = 0, shift = 0, byte;
      do {
        byte = encoded.charCodeAt(index++) - 63;
        result |= (byte & 0x1f) << shift;
        shift += 5;
      } while (byte >= 0x20 && index <= encoded.length);
      const delta = result & 1 ? ~(result >> 1) : result >> 1;
      if (axis === 0) lat += delta; else lng += delta;
    }
    points.push([lat / factor, lng / factor]);
  }
  return points;
}
