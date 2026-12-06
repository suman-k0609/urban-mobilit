import { useState, useCallback, useRef } from "react";
import axios from "axios";
import ModelComparisonTable from "./components/ModelComparisonTable";
import SearchPanel from "./components/SearchPanel";
import TrafficMap from "./components/TrafficMap";
import RouteCard from "./components/RouteCard";
import SegmentBreakdown from "./components/SegmentBreakdown";
import SummaryBar from "./components/SummaryBar";
import MOOSliders from "./components/MOOSliders";
import EnvironmentalCard from "./components/EnvironmentalCard";
import StrategyMatrix from "./components/StrategyMatrix";

const API_BASE = import.meta.env.VITE_API_BASE || "http://localhost:8000";

export default function App() {
  const [trafficData, setTrafficData] = useState(null);
  const [selectedRouteId, setSelectedRouteId] = useState(null);
  const [loading, setLoading] = useState(false);
  const [reRankLoading, setReRankLoading] = useState(false);
  const [error, setError] = useState(null);

  // MOO preference weights state
  const [mooWeights, setMooWeights] = useState({
    w_time: 0.30,
    w_eco: 0.30,
    w_traffic: 0.20,
    w_pollution: 0.20,
  });

  const lastSearchParams = useRef(null);

  // Core fetch function
  const doFetch = useCallback(async (params) => {
    setLoading(true);
    setError(null);
    lastSearchParams.current = params;

    try {
      const payload = {
        ...params,
        user_preferences: mooWeights,
      };

      const { data } = await axios.post(`${API_BASE}/traffic/fetch`, payload);
      setTrafficData(data);
      setSelectedRouteId(data.recommended_route_id);
    } catch (err) {
      const detail = err.response?.data?.detail || err.message || "Unknown error";
      setError(detail);
    } finally {
      setLoading(false);
    }
  }, [mooWeights]);

  // Fast local re-rank with updated MOO weights without re-fetching API
  const handleReRank = async () => {
    if (!trafficData || !trafficData.routes.length) return;

    setReRankLoading(true);
    try {
      const { data } = await axios.post(`${API_BASE}/traffic/rerank`, {
        routes: trafficData.routes,
        user_preferences: mooWeights,
        origin: trafficData.origin,
        destination: trafficData.destination,
        powertrain: trafficData.powertrain,
      });
      setTrafficData((prev) => ({
        ...prev,
        routes: data.routes,
        recommended_route_id: data.recommended_route_id,
        strategy_comparison: data.strategy_comparison || prev.strategy_comparison,
        user_preferences: mooWeights,
      }));
      setSelectedRouteId(data.recommended_route_id);
    } catch (err) {
      console.error("Re-rank error:", err);
    } finally {
      setReRankLoading(false);
    }
  };

  const selectedRoute = trafficData?.routes?.find((r) => r.route_id === selectedRouteId);
  const r2Score = trafficData?.ml_model_metrics?.r2_score;

  return (
    <div className="min-h-screen bg-slate-950 flex flex-col text-slate-100 font-sans">
      {/* Header */}
      <header className="bg-slate-900/90 border-b border-slate-800 px-6 py-4 flex items-center justify-between z-10">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-xl bg-gradient-to-tr from-emerald-600 to-teal-400 flex items-center justify-center text-xl shadow-lg shadow-emerald-500/20">
            🌱
          </div>
          <div>
            <h1 className="text-lg font-extrabold text-transparent bg-clip-text bg-gradient-to-r from-emerald-400 via-teal-300 to-cyan-400">
              AI Sustainable Urban Mobility
            </h1>
            <p className="text-xs text-slate-400">
              Real-Time Traffic + Scikit-Learn ML Predictor + CO₂ Engine + TOPSIS MOO Optimization
            </p>
          </div>
        </div>

        <div className="flex items-center gap-4 text-xs font-mono">
          {r2Score !== undefined && (
            <div className="bg-slate-800 px-3 py-1.5 rounded-lg border border-slate-700/80 text-cyan-300 flex items-center gap-1.5">
              <span className="w-2 h-2 rounded-full bg-cyan-400 animate-pulse" />
              <span>ML R² Score: {r2Score}</span>
            </div>
          )}
          <div className="bg-slate-800 px-3 py-1.5 rounded-lg border border-slate-700/80 text-emerald-400 flex items-center gap-1.5">
            <span className="w-2 h-2 rounded-full bg-emerald-400 animate-pulse" />
            <span>Multi-Objective Engine Active</span>
          </div>
        </div>
      </header>

      {/* Summary Bar */}
      {trafficData && (
        <div className="px-6 pt-4">
          <SummaryBar data={trafficData} />
        </div>
      )}

      {/* Simulated Mode Banner */}
      {trafficData?.is_simulated && (
        <div className="mx-6 mt-4 bg-amber-950/90 border border-amber-500/70 rounded-xl p-3.5 px-4 text-amber-200 text-xs flex flex-col sm:flex-row sm:items-center justify-between gap-2 shadow-lg shadow-amber-950/40">
          <div className="flex items-center gap-2.5 font-medium">
            <span className="text-base">🧪</span>
            <div>
              <div>
                <strong>Simulated Mode</strong> — Operating with Offline Synthetic Routes
              </div>
              {trafficData.warning && (
                <div className="text-[11px] text-amber-300/90 font-normal mt-0.5">
                  Notice: {trafficData.warning}
                </div>
              )}
            </div>
          </div>
          <span className="text-[10px] font-mono bg-amber-900/60 text-amber-300 border border-amber-600/40 px-2 py-0.5 rounded-full uppercase tracking-wider font-semibold self-start sm:self-auto">
            Offline Synthetic Routes
          </span>
        </div>
      )}

      {/* Error Banner */}
      {error && (
        <div className="mx-6 mt-4 bg-rose-950/80 border border-rose-600/50 rounded-xl p-4 text-rose-200 text-xs">
          <strong>Error fetching traffic:</strong> {error}
        </div>
      )}

      {/* Main Grid */}
      <main className="flex-1 grid grid-cols-1 lg:grid-cols-[320px_1fr_360px] gap-5 p-6 min-h-0">
        {/* Left Column: Search Panel + MOO Preference Sliders */}
        <aside className="flex flex-col gap-5 min-h-0">
          <SearchPanel onSearch={doFetch} loading={loading} />
          <MOOSliders
            weights={mooWeights}
            onChange={setMooWeights}
            onReRank={handleReRank}
            loading={reRankLoading}
          />
        </aside>

        {/* Center Column: Traffic Map + Strategy Matrix / Environmental Breakdown */}
        <section className="flex flex-col gap-4 min-h-[450px]">
          <div className="flex-1 min-h-[350px]">
            <TrafficMap
              routes={trafficData?.routes || []}
              selectedRouteId={selectedRouteId}
              onSelectRoute={setSelectedRouteId}
            />
          </div>
          {trafficData && (
            <StrategyMatrix
              data={trafficData}
              selectedRouteId={selectedRouteId}
              onSelectRoute={setSelectedRouteId}
            />
          )}
          {selectedRoute && (
            <EnvironmentalCard
              route={selectedRoute}
              powertrain={trafficData?.powertrain || "PETROL"}
            />
          )}
        </section>

        {/* Right Column: Ranked Route Cards */}
        <aside className="overflow-y-auto flex flex-col gap-3 min-h-0 max-h-[calc(100vh-160px)] pr-1">
          {loading && (
            <div className="bg-slate-900/90 rounded-xl p-8 flex flex-col items-center gap-3 text-center animate-pulse">
              <div className="w-10 h-10 border-2 border-emerald-400 border-t-transparent rounded-full animate-spin" />
              <p className="text-sm font-semibold text-emerald-400">Executing Full Stack ML Pipeline...</p>
              <p className="text-xs text-slate-400">
                1. Routing API Traffic Retrieval<br />
                2. ML Travel Time Prediction<br />
                3. CO₂ Physics Calculations<br />
                4. TOPSIS MOO Route Ranking
              </p>
            </div>
          )}

          {!loading && !trafficData && !error && (
            <div className="bg-slate-900/80 border border-slate-800 rounded-xl p-8 flex flex-col items-center gap-3 text-center text-slate-400">
              <span className="text-4xl">🚘</span>
              <p className="text-sm font-semibold text-slate-200">Ready to Optimize Routes</p>
              <p className="text-xs text-slate-400">
                Enter your origin & destination to rank candidate routes by Travel Time, Traffic Jams, CO₂ Footprint, and Pollution Exposure.
              </p>
            </div>
          )}

          {trafficData?.routes?.map((route) => (
            <RouteCard
              key={route.route_id}
              route={route}
              isSelected={route.route_id === selectedRouteId}
              isRecommended={route.route_id === trafficData.recommended_route_id}
              onSelect={() => setSelectedRouteId(route.route_id)}
            />
          ))}
        </aside>
      </main>

      {/* Segment Breakdown Table */}
      {selectedRoute && selectedRoute.segments.length > 0 && (
        <div className="px-6 pb-6">
          <SegmentBreakdown route={selectedRoute} />
        </div>
      )}
      <ModelComparisonTable />

      {/* Footer */}
      <footer className="border-t border-slate-800 px-6 py-3 flex items-center justify-between text-[11px] text-slate-500">
        <p>AI-Driven Sustainable Urban Mobility Platform — Full Stack &amp; Data Science System</p>
        <p className="font-mono">Google Routes API • Scikit-Learn • TOPSIS MOO • Leaflet Map</p>
      </footer>
    </div>
  );
}
