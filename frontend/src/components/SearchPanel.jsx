import { useState } from "react";

const POWERTRAIN_OPTIONS = [
  { value: "PETROL", label: "⛽ Petrol Car" },
  { value: "DIESEL", label: "🛢️ Diesel Car" },
  { value: "HYBRID", label: "🔋 Hybrid" },
  { value: "ELECTRIC", label: "⚡ EV" },
  { value: "MOTORCYCLE", label: "🏍️ Motorcycle (Two-Wheeler)" },
  { value: "BUS", label: "🚌 Bus" },
];

export default function SearchPanel({ onSearch, loading }) {
  const [origin, setOrigin] = useState("Hyderabad, India");
  const [destination, setDestination] = useState("Secunderabad, India");
  const [powertrain, setPowertrain] = useState("PETROL");
  const [departureTime, setDepartureTime] = useState("");

  function handleSwap() {
    const temp = origin;
    setOrigin(destination);
    setDestination(temp);
  }

  function handleSubmit(e) {
    e.preventDefault();
    if (!origin.trim() || !destination.trim()) return;

    let vehicleType = "CAR";
    if (powertrain === "MOTORCYCLE") vehicleType = "MOTORCYCLE";
    if (powertrain === "ELECTRIC") vehicleType = "ELECTRIC";

    onSearch({
      origin: origin.trim(),
      destination: destination.trim(),
      vehicle_type: vehicleType,
      powertrain: powertrain,
      departure_time: departureTime ? new Date(departureTime).toISOString() : null,
    });
  }

  return (
    <div className="bg-slate-900/90 backdrop-blur-md rounded-xl border border-slate-700/80 p-5 shadow-xl flex flex-col gap-4 text-slate-100">
      <div>
        <h2 className="text-lg font-bold text-emerald-400 mb-1 flex items-center gap-2">
          <span>🚀</span> Route Optimization Search
        </h2>
        <p className="text-xs text-slate-400">
          Real-Time Traffic + ML Delay Prediction + Environmental CO₂ Engine
        </p>
      </div>

      <form onSubmit={handleSubmit} className="flex flex-col gap-3">
        {/* Origin */}
        <div className="flex flex-col gap-1">
          <div className="flex justify-between items-center">
            <label htmlFor="origin" className="text-xs font-semibold text-slate-300 uppercase tracking-wider">
              Origin
            </label>
            <button
              type="button"
              onClick={handleSwap}
              className="text-[11px] text-slate-400 hover:text-emerald-400 flex items-center gap-1 px-2 py-0.5 rounded bg-slate-800/80 border border-slate-700/60 transition"
              title="Swap Origin and Destination"
            >
              <span>⇄</span> Swap
            </button>
          </div>
          <div className="relative">
            <span className="absolute left-3 top-1/2 -translate-y-1/2 text-emerald-400 text-sm">📍</span>
            <input
              id="origin"
              type="text"
              value={origin}
              onChange={e => setOrigin(e.target.value)}
              placeholder="e.g. Hyderabad, India"
              required
              className="w-full pl-9 pr-3 py-2 rounded-lg bg-slate-800 border border-slate-700 focus:border-emerald-500 focus:ring-1 focus:ring-emerald-500 outline-none text-xs text-white placeholder:text-slate-500"
            />
          </div>
        </div>

        {/* Destination */}
        <div className="flex flex-col gap-1">
          <label htmlFor="destination" className="text-xs font-semibold text-slate-300 uppercase tracking-wider">
            Destination
          </label>
          <div className="relative">
            <span className="absolute left-3 top-1/2 -translate-y-1/2 text-cyan-400 text-sm">🎯</span>
            <input
              id="destination"
              type="text"
              value={destination}
              onChange={e => setDestination(e.target.value)}
              placeholder="e.g. Secunderabad, India"
              required
              className="w-full pl-9 pr-3 py-2 rounded-lg bg-slate-800 border border-slate-700 focus:border-cyan-500 focus:ring-1 focus:ring-cyan-500 outline-none text-xs text-white placeholder:text-slate-500"
            />
          </div>
        </div>

        {/* Vehicle Powertrain */}
        <div className="flex flex-col gap-1">
          <label className="text-xs font-semibold text-slate-300 uppercase tracking-wider">
            Vehicle & Powertrain
          </label>
          <div className="grid grid-cols-3 gap-1.5">
            {POWERTRAIN_OPTIONS.map(opt => (
              <button
                key={opt.value}
                type="button"
                onClick={() => setPowertrain(opt.value)}
                className={`py-1.5 px-1 rounded-lg text-xs font-medium border transition ${
                  powertrain === opt.value
                    ? "bg-emerald-600/30 border-emerald-500 text-emerald-300 shadow-sm"
                    : "bg-slate-800 border-slate-700 text-slate-400 hover:border-slate-600 hover:text-slate-200"
                }`}
              >
                {opt.label}
              </button>
            ))}
          </div>

          {/* Two-Wheeler / Motorcycle badge indicator */}
          {powertrain === "MOTORCYCLE" && (
            <div className="mt-1 flex items-center justify-between px-2.5 py-1.5 rounded-lg bg-emerald-950/70 border border-emerald-500/40 text-[11px] text-emerald-300">
              <span className="flex items-center gap-1.5 font-semibold">
                <span>🏍️</span> Motorcycle (Two-Wheeler)
              </span>
              <span className="text-[10px] bg-emerald-900/80 text-emerald-300 border border-emerald-600/40 px-2 py-0.5 rounded font-mono font-medium">
                TWO_WHEELER Mode Active
              </span>
            </div>
          )}
        </div>

        {/* Departure Time */}
        <div className="flex flex-col gap-1">
          <label htmlFor="departureTime" className="text-xs font-semibold text-slate-300 uppercase tracking-wider">
            Departure Time (Optional ML Forecast)
          </label>
          <input
            id="departureTime"
            type="datetime-local"
            value={departureTime}
            min={new Date().toISOString().slice(0, 16)}
            onChange={e => setDepartureTime(e.target.value)}
            className="w-full px-3 py-2 rounded-lg bg-slate-800 border border-slate-700 focus:border-emerald-500 outline-none text-xs text-slate-200"
          />
        </div>

        {/* Submit */}
        <button
          type="submit"
          disabled={loading}
          className="mt-1 w-full py-2.5 rounded-lg font-bold text-xs tracking-wide bg-gradient-to-r from-emerald-600 to-teal-500 hover:from-teal-500 hover:to-emerald-600 text-white shadow-lg transition-all disabled:opacity-50 flex items-center justify-center gap-2"
        >
          {loading ? (
            <>
              <span className="inline-block w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin" />
              Computing MOO Routes…
            </>
          ) : (
            <>⚡ Optimize Routes</>
          )}
        </button>
      </form>
    </div>
  );
}
