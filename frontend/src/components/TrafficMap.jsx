/**
 * TrafficMap — Leaflet map showing color-coded route polylines.
 *
 * For the selected route, each SpeedSegment is rendered as its own
 * Polyline layer using points[start_idx..end_idx] from the decoded
 * full-route polyline.  This gives pixel-perfect traffic coloring.
 *
 * Other routes are shown as faint grey polylines for context.
 */
import { useEffect } from "react";
import { MapContainer, TileLayer, Polyline, CircleMarker, Tooltip, useMap } from "react-leaflet";
import "leaflet/dist/leaflet.css";
import { decodePolyline, getBounds } from "../utils";

const DARK_TILE = "https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png";
const TILE_ATTR = '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors';

/** Child component that pans/zooms map when the selected route changes. */
function BoundsFitter({ points }) {
  const map = useMap();
  useEffect(() => {
    const bounds = getBounds(points);
    if (bounds) {
      map.fitBounds(bounds, { padding: [40, 40], animate: true });
    }
  }, [points, map]);
  return null;
}

export default function TrafficMap({ routes, selectedRouteId, onSelectRoute }) {
  const selectedRoute = routes?.find(r => r.route_id === selectedRouteId);
  const decodedSelected = selectedRoute?.polyline
    ? decodePolyline(selectedRoute.polyline)
    : [];

  // Default center — will be overridden by BoundsFitter
  const center = decodedSelected.length
    ? decodedSelected[Math.floor(decodedSelected.length / 2)]
    : [20.5937, 78.9629]; // India fallback

  return (
    <div className="relative w-full h-full min-h-[400px] rounded-2xl overflow-hidden shadow-card">
      {/* Map attribution pill */}
      <div className="absolute top-3 left-3 z-[1000] glass px-3 py-1.5 rounded-xl">
        <span className="text-[10px] text-slate-400 font-medium">
          🗺️ OpenStreetMap
        </span>
      </div>

      <MapContainer
        center={center}
        zoom={12}
        style={{ width: "100%", height: "100%" }}
        zoomControl={true}
        attributionControl={true}
      >
        <TileLayer url={DARK_TILE} attribution={TILE_ATTR} />

        {/* Fit map to selected route */}
        {decodedSelected.length > 0 && (
          <BoundsFitter points={decodedSelected} />
        )}

        {/* Other (non-selected) routes — clickable ghost lines */}
        {routes?.filter(r => r.route_id !== selectedRouteId).map(route => {
          const pts = route.polyline ? decodePolyline(route.polyline) : [];
          return pts.length > 0 ? (
            <Polyline
              key={`ghost-${route.route_id}`}
              positions={pts}
              eventHandlers={{
                click: () => onSelectRoute && onSelectRoute(route.route_id),
              }}
              pathOptions={{ color: "#475569", weight: 4, opacity: 0.65, dashArray: "6 4" }}
            />
          ) : null;
        })}

        {/* Selected route — segment-by-segment coloured polylines */}
        {selectedRoute && decodedSelected.length > 0 &&
          selectedRoute.segments.map((seg, i) => {
            const segPoints = decodedSelected.slice(seg.start_idx, seg.end_idx + 1);
            return segPoints.length > 1 ? (
              <Polyline
                key={`seg-${i}`}
                positions={segPoints}
                pathOptions={{
                  color: seg.color,
                  weight: 6,
                  opacity: 0.92,
                  lineCap: "round",
                  lineJoin: "round",
                }}
              />
            ) : null;
          })
        }

        {/* If selected route has no segments yet, show full polyline in purple */}
        {selectedRoute && decodedSelected.length > 0 && selectedRoute.segments.length === 0 && (
          <Polyline
            positions={decodedSelected}
            pathOptions={{ color: "#6366f1", weight: 5, opacity: 0.8 }}
          />
        )}

        {/* Start / Origin Pin */}
        {decodedSelected.length > 0 && (
          <CircleMarker
            center={decodedSelected[0]}
            radius={8}
            pathOptions={{ color: "#10b981", fillColor: "#34d399", fillOpacity: 0.95, weight: 3 }}
          >
            <Tooltip permanent direction="top" offset={[0, -10]}>
              <span className="font-bold text-[10px] text-emerald-900">📍 Origin</span>
            </Tooltip>
          </CircleMarker>
        )}

        {/* Finish / Destination Pin */}
        {decodedSelected.length > 0 && (
          <CircleMarker
            center={decodedSelected[decodedSelected.length - 1]}
            radius={8}
            pathOptions={{ color: "#06b6d4", fillColor: "#22d3ee", fillOpacity: 0.95, weight: 3 }}
          >
            <Tooltip permanent direction="top" offset={[0, -10]}>
              <span className="font-bold text-[10px] text-cyan-900">🏁 Destination</span>
            </Tooltip>
          </CircleMarker>
        )}
      </MapContainer>

      {/* No data overlay */}
      {(!routes || routes.length === 0) && (
        <div className="absolute inset-0 flex flex-col items-center justify-center bg-bg-base/70 z-[999]">
          <span className="text-4xl mb-3">🗺️</span>
          <p className="text-slate-300 font-medium text-sm">Enter a route to see live traffic</p>
          <p className="text-slate-500 text-xs mt-1">Color-coded polylines will appear here</p>
        </div>
      )}
    </div>
  );
}
