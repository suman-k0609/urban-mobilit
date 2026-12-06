import React from 'react';

export default function EnvironmentalCard({ route, powertrain = "PETROL" }) {
  if (!route) return null;

  const envScore = route.environmental_score || 50;
  const isEv = route.unit === 'kWh';
  const displayPowertrain = route.powertrain_label || powertrain;

  return (
    <div className="bg-slate-900/90 backdrop-blur-md rounded-xl border border-slate-700/80 p-5 text-slate-100 shadow-xl">
      <div className="flex items-center justify-between mb-3">
        <h3 className="font-bold text-base text-emerald-400 flex items-center gap-2">
          <span>🌿</span> Environmental CO₂ Footprint
          <span className="text-xs font-normal text-slate-400">({displayPowertrain})</span>
        </h3>
        <span className="px-2.5 py-1 bg-emerald-950 border border-emerald-600/50 text-emerald-300 font-mono text-xs font-bold rounded-full">
          Score: {envScore} / 100
        </span>
      </div>

      <div className="grid grid-cols-2 gap-3 mb-3 text-xs">
        <div className="bg-slate-800/80 p-3 rounded-lg border border-slate-700/60">
          <div className="text-slate-400 font-medium mb-1">Route CO₂ Emissions</div>
          <div className="text-xl font-bold text-slate-100 font-mono">
            {route.co2_emissions_kg} <span className="text-xs text-slate-400">kg CO₂</span>
          </div>
          <div className="text-[10px] text-slate-400 mt-1">
            {route.co2_per_km_g} g CO₂/km
          </div>
          {route.effective_co2_kg != null && route.effective_co2_kg > 0 && route.effective_co2_kg !== route.co2_emissions_kg && (
            <div className="mt-1.5 pt-1.5 border-t border-slate-700/60 text-[11px] text-emerald-300 font-mono font-semibold">
              👥 Per Passenger: {route.effective_co2_kg} kg CO₂
              <span className="block text-[9px] text-slate-400 font-normal">(Based on N=25 bus occupancy)</span>
            </div>
          )}
        </div>

        <div className="bg-slate-800/80 p-3 rounded-lg border border-slate-700/60">
          <div className="text-slate-400 font-medium mb-1">
            {isEv ? 'Energy Consumed' : 'Fuel Consumed'}
          </div>
          <div className="text-xl font-bold text-amber-300 font-mono">
            {route.fuel_energy_consumed} <span className="text-xs text-slate-400">{route.unit}</span>
          </div>
          <div className="text-[10px] text-slate-400 mt-1">
            Traffic multiplier: {route.congestion_multiplier ? Number(route.congestion_multiplier).toFixed(2) : '1.00'}x
          </div>
        </div>
      </div>

      {route.ev_co2_savings_kg > 0 && (
        <div className="bg-emerald-950/40 border border-emerald-500/40 p-2.5 rounded-lg flex items-center gap-2 text-xs text-emerald-300">
          <span className="text-base">⚡</span>
          <div>
            <strong>EV Carbon Offset:</strong> Saves{' '}
            <span className="font-mono font-bold text-emerald-200">
              {route.ev_co2_savings_kg} kg CO₂
            </span>{' '}
            vs Petrol Car equivalent!
          </div>
        </div>
      )}
    </div>
  );
}
