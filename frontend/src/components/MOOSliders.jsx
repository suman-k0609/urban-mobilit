import React from 'react';

const PRESETS = [
  { label: 'Balanced MOO', weights: { w_time: 0.30, w_eco: 0.30, w_traffic: 0.20, w_pollution: 0.20 } },
  { label: 'Eco-Warrior 🌿', weights: { w_time: 0.10, w_eco: 0.70, w_traffic: 0.10, w_pollution: 0.10 } },
  { label: 'Fastest ETA ⚡', weights: { w_time: 0.70, w_eco: 0.10, w_traffic: 0.10, w_pollution: 0.10 } },
  { label: 'Bypass Traffic 🚗', weights: { w_time: 0.10, w_eco: 0.10, w_traffic: 0.70, w_pollution: 0.10 } },
];

export default function MOOSliders({ weights, onChange, onReRank, loading }) {
  const total = (weights.w_time || 0) + (weights.w_eco || 0) + (weights.w_traffic || 0) + (weights.w_pollution || 0) || 1.0;
  const pTime = Math.round(((weights.w_time || 0) / total) * 100);
  const pEco = Math.round(((weights.w_eco || 0) / total) * 100);
  const pTraffic = Math.round(((weights.w_traffic || 0) / total) * 100);
  const pPollution = 100 - (pTime + pEco + pTraffic);

  const handleSlider = (key, val) => {
    const rawVal = parseFloat(val);
    const newWeights = { ...weights, [key]: rawVal };
    onChange(newWeights);
  };

  const applyPreset = (presetWeights) => {
    onChange(presetWeights);
  };

  return (
    <div className="bg-slate-900/90 backdrop-blur-md rounded-xl border border-slate-700/80 p-5 text-slate-100 shadow-xl">
      <div className="flex items-center justify-between mb-4">
        <div>
          <h3 className="font-bold text-lg text-emerald-400 flex items-center gap-2">
            <span>🎯</span> Multi-Objective Preferences (TOPSIS)
          </h3>
          <p className="text-xs text-slate-400">
            Customize weighting vector to dynamically rank routes
          </p>
        </div>
        <button
          onClick={onReRank}
          disabled={loading}
          className="px-3 py-1.5 bg-emerald-600 hover:bg-emerald-500 disabled:opacity-50 text-white text-xs font-semibold rounded-lg shadow-md transition-all flex items-center gap-1"
        >
          <span>⚡</span> {loading ? 'Re-scoring...' : 'Apply Weights'}
        </button>
      </div>

      {/* Preset Buttons */}
      <div className="grid grid-cols-2 gap-2 mb-4">
        {PRESETS.map((p) => (
          <button
            key={p.label}
            onClick={() => applyPreset(p.weights)}
            className="px-2.5 py-1.5 bg-slate-800 hover:bg-slate-700 border border-slate-600/60 rounded-md text-xs font-medium text-slate-200 transition-colors text-left"
          >
            {p.label}
          </button>
        ))}
      </div>

      {/* Sliders Grid */}
      <div className="space-y-3 text-xs">
        <div>
          <div className="flex justify-between font-medium mb-1">
            <span className="text-blue-400">⏱️ Travel Time (w_time)</span>
            <span className="font-mono text-slate-300">{pTime}%</span>
          </div>
          <input
            type="range"
            min="0.05"
            max="0.80"
            step="0.05"
            value={weights.w_time}
            onChange={(e) => handleSlider('w_time', e.target.value)}
            className="w-full accent-blue-500 h-1.5 bg-slate-700 rounded-lg cursor-pointer"
          />
        </div>

        <div>
          <div className="flex justify-between font-medium mb-1">
            <span className="text-emerald-400">🌱 CO₂ Emissions (w_eco)</span>
            <span className="font-mono text-slate-300">{pEco}%</span>
          </div>
          <input
            type="range"
            min="0.05"
            max="0.80"
            step="0.05"
            value={weights.w_eco}
            onChange={(e) => handleSlider('w_eco', e.target.value)}
            className="w-full accent-emerald-500 h-1.5 bg-slate-700 rounded-lg cursor-pointer"
          />
        </div>

        <div>
          <div className="flex justify-between font-medium mb-1">
            <span className="text-amber-400">🚥 Traffic Avoidance (w_traffic)</span>
            <span className="font-mono text-slate-300">{pTraffic}%</span>
          </div>
          <input
            type="range"
            min="0.05"
            max="0.80"
            step="0.05"
            value={weights.w_traffic}
            onChange={(e) => handleSlider('w_traffic', e.target.value)}
            className="w-full accent-amber-500 h-1.5 bg-slate-700 rounded-lg cursor-pointer"
          />
        </div>

        <div>
          <div className="flex justify-between font-medium mb-1">
            <span className="text-purple-400">🌫️ Air Quality Protection (w_air)</span>
            <span className="font-mono text-slate-300">{pPollution}%</span>
          </div>
          <input
            type="range"
            min="0.05"
            max="0.80"
            step="0.05"
            value={weights.w_pollution}
            onChange={(e) => handleSlider('w_pollution', e.target.value)}
            className="w-full accent-purple-500 h-1.5 bg-slate-700 rounded-lg cursor-pointer"
          />
        </div>
      </div>
    </div>
  );
}
