/**
 * Decodes a Google Maps encoded polyline string into [lat, lng] pairs.
 * Inline implementation avoids an extra npm dependency.
 */
export function decodePolyline(encoded) {
  const points = [];
  let index = 0, lat = 0, lng = 0;
  while (index < encoded.length) {
    let b, shift = 0, result = 0;
    do {
      b = encoded.charCodeAt(index++) - 63;
      result |= (b & 0x1f) << shift;
      shift += 5;
    } while (b >= 0x20);
    const dlat = result & 1 ? ~(result >> 1) : result >> 1;
    lat += dlat;
    shift = 0;
    result = 0;
    do {
      b = encoded.charCodeAt(index++) - 63;
      result |= (b & 0x1f) << shift;
      shift += 5;
    } while (b >= 0x20);
    const dlng = result & 1 ? ~(result >> 1) : result >> 1;
    lng += dlng;
    points.push([lat / 1e5, lng / 1e5]);
  }
  return points;
}

/** Returns a Leaflet bounds array [[minLat,minLng],[maxLat,maxLng]] from points. */
export function getBounds(points) {
  if (!points.length) return null;
  let minLat = Infinity, maxLat = -Infinity, minLng = Infinity, maxLng = -Infinity;
  for (const [lat, lng] of points) {
    if (lat < minLat) minLat = lat;
    if (lat > maxLat) maxLat = lat;
    if (lng < minLng) minLng = lng;
    if (lng > maxLng) maxLng = lng;
  }
  return [[minLat - 0.005, minLng - 0.005], [maxLat + 0.005, maxLng + 0.005]];
}

/** Traffic level → Tailwind colour name mapping. */
export const LEVEL_COLORS = {
  LOW:      { text: "text-traffic-normal", bg: "bg-traffic-normal/10", border: "border-traffic-normal/30", hex: "#22c55e" },
  MODERATE: { text: "text-traffic-slow",   bg: "bg-traffic-slow/10",   border: "border-traffic-slow/30",   hex: "#f59e0b" },
  HEAVY:    { text: "text-traffic-jam",    bg: "bg-traffic-jam/10",    border: "border-traffic-jam/30",    hex: "#ef4444" },
  SEVERE:   { text: "text-traffic-jam",    bg: "bg-traffic-jam/10",    border: "border-traffic-jam/30",    hex: "#ef4444" },
};

export const SPEED_HEX = {
  NORMAL:      "#22c55e",
  SLOW:        "#f59e0b",
  TRAFFIC_JAM: "#ef4444",
  UNSPECIFIED: "#94a3b8",
};
