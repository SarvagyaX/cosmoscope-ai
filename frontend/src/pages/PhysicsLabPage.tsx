import { useState } from "react";
import { Atom } from "lucide-react";
import { apiRequest } from "../api/client";

type CalcTab = "black-hole" | "cosmology" | "orbit" | "stellar" | "exoplanet-temp" | "gw";

const TABS: { id: CalcTab; label: string }[] = [
  { id: "black-hole", label: "Schwarzschild Radius" },
  { id: "cosmology", label: "Cosmological Distance" },
  { id: "orbit", label: "Orbital Period" },
  { id: "stellar", label: "Stellar Properties" },
  { id: "exoplanet-temp", label: "Exoplanet Eq. Temp" },
  { id: "gw", label: "GW Binary Inspiral" },
];

export function PhysicsLabPage() {
  const [activeTab, setActiveTab] = useState<CalcTab>("black-hole");
  const [result, setResult] = useState<Record<string, unknown> | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // Calculator inputs
  const [bhMass, setBhMass] = useState("10");
  const [bhUnit, setBhUnit] = useState("solar_mass");

  const [z, setZ] = useState("1.0");
  const [cosmoModel, setCosmoModel] = useState("Planck18");

  const [orbMass, setOrbMass] = useState("1.0");
  const [orbMassUnit, setOrbMassUnit] = useState("solar_mass");
  const [orbRadius, setOrbRadius] = useState("1.0");
  const [orbRadiusUnit, setOrbRadiusUnit] = useState("au");

  const [stellarSolve, setStellarSolve] = useState("luminosity");
  const [stRad, setStRad] = useState("1.0");
  const [stTemp, setStTemp] = useState("5772");
  const [stLum, setStLum] = useState("1.0");

  const [eqLum, setEqLum] = useState("1.0");
  const [eqDist, setEqDist] = useState("1.0");
  const [eqAlbedo, setEqAlbedo] = useState("0.3");
  const [eqRedist, setEqRedist] = useState("full");

  const [gwM1, setGwM1] = useState("35.6");
  const [gwM2, setGwM2] = useState("30.6");
  const [gwDist, setGwDist] = useState("440");
  const [gwFreq, setGwFreq] = useState("100");

  const runCalculation = async (endpoint: string, body: Record<string, unknown>) => {
    setLoading(true);
    setError(null);
    try {
      const data = await apiRequest<Record<string, unknown>>(endpoint, {
        method: "POST",
        body: JSON.stringify(body),
      });
      setResult(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Calculation failed.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="font-display text-2xl sm:text-3xl font-bold text-white flex items-center gap-2.5">
          <Atom className="h-7 w-7 text-cyan-400" />
          <span>Cosmic Physics Laboratory</span>
        </h1>
        <p className="text-sm text-slate-400">
          Deterministic Python astrophysics engine powered by Astropy constants, FLRW cosmology, and SciPy.
        </p>
      </div>

      {/* Tabs */}
      <div className="flex flex-wrap gap-2">
        {TABS.map((t) => (
          <button
            key={t.id}
            type="button"
            onClick={() => {
              setActiveTab(t.id);
              setResult(null);
              setError(null);
            }}
            className={`px-3.5 py-2 rounded-lg text-xs font-medium border transition ${
              activeTab === t.id
                ? "bg-cyan-500/15 border-cyan-500/40 text-cyan-200"
                : "bg-slate-900/60 border-slate-800 text-slate-400 hover:text-white"
            }`}
          >
            {t.label}
          </button>
        ))}
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Input Form Panel */}
        <div className="glass-panel rounded-xl p-5">
          {activeTab === "black-hole" && (
            <form
              onSubmit={(e) => {
                e.preventDefault();
                void runCalculation("/api/physics/black-hole", {
                  mass: Number(bhMass),
                  mass_unit: bhUnit,
                });
              }}
              className="space-y-4"
            >
              <h2 className="font-display text-lg font-semibold text-white">
                Schwarzschild Radius Calculator
              </h2>
              <div>
                <label htmlFor="bh-mass" className="block text-xs text-slate-300 mb-1">
                  Black Hole Mass
                </label>
                <input
                  id="bh-mass"
                  type="number"
                  step="any"
                  required
                  value={bhMass}
                  onChange={(e) => setBhMass(e.target.value)}
                  className="w-full rounded-lg bg-slate-950 border border-slate-800 px-3 py-2 text-sm text-white"
                />
              </div>
              <div>
                <label htmlFor="bh-unit" className="block text-xs text-slate-300 mb-1">
                  Mass Unit
                </label>
                <select
                  id="bh-unit"
                  value={bhUnit}
                  onChange={(e) => setBhUnit(e.target.value)}
                  className="w-full rounded-lg bg-slate-950 border border-slate-800 px-3 py-2 text-sm text-white"
                >
                  <option value="solar_mass">Solar Masses (M☉)</option>
                  <option value="kg">Kilograms (kg)</option>
                  <option value="earth_mass">Earth Masses (M⊕)</option>
                  <option value="jupiter_mass">Jupiter Masses (M_J)</option>
                </select>
              </div>
              <button
                type="submit"
                disabled={loading}
                className="w-full rounded-lg bg-cyan-500 hover:bg-cyan-400 text-slate-950 font-semibold py-2 text-sm"
              >
                {loading ? "Computing..." : "Calculate Schwarzschild Radius"}
              </button>
            </form>
          )}

          {activeTab === "cosmology" && (
            <form
              onSubmit={(e) => {
                e.preventDefault();
                void runCalculation("/api/physics/cosmology", {
                  redshift: Number(z),
                  model: cosmoModel,
                });
              }}
              className="space-y-4"
            >
              <h2 className="font-display text-lg font-semibold text-white">
                Cosmological Distance Calculator (Astropy)
              </h2>
              <div>
                <label htmlFor="cosmo-z" className="block text-xs text-slate-300 mb-1">
                  Redshift (z, 0 to 50)
                </label>
                <input
                  id="cosmo-z"
                  type="number"
                  step="0.01"
                  required
                  value={z}
                  onChange={(e) => setZ(e.target.value)}
                  className="w-full rounded-lg bg-slate-950 border border-slate-800 px-3 py-2 text-sm text-white"
                />
              </div>
              <div>
                <label htmlFor="cosmo-model" className="block text-xs text-slate-300 mb-1">
                  Cosmological Model
                </label>
                <select
                  id="cosmo-model"
                  value={cosmoModel}
                  onChange={(e) => setCosmoModel(e.target.value)}
                  className="w-full rounded-lg bg-slate-950 border border-slate-800 px-3 py-2 text-sm text-white"
                >
                  <option value="Planck18">Planck 2018 (Flat ΛCDM)</option>
                  <option value="Planck15">Planck 2015 (Flat ΛCDM)</option>
                  <option value="WMAP9">WMAP 9-Year (Flat ΛCDM)</option>
                </select>
              </div>
              <button
                type="submit"
                disabled={loading}
                className="w-full rounded-lg bg-cyan-500 hover:bg-cyan-400 text-slate-950 font-semibold py-2 text-sm"
              >
                {loading ? "Computing..." : "Compute Cosmological Distances"}
              </button>
            </form>
          )}

          {activeTab === "orbit" && (
            <form
              onSubmit={(e) => {
                e.preventDefault();
                void runCalculation("/api/physics/orbit", {
                  central_mass: Number(orbMass),
                  mass_unit: orbMassUnit,
                  orbital_radius: Number(orbRadius),
                  radius_unit: orbRadiusUnit,
                });
              }}
              className="space-y-4"
            >
              <h2 className="font-display text-lg font-semibold text-white">
                Keplerian Orbital Period Calculator
              </h2>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs text-slate-300 mb-1">Central Mass</label>
                  <input
                    type="number"
                    step="any"
                    value={orbMass}
                    onChange={(e) => setOrbMass(e.target.value)}
                    className="w-full rounded-lg bg-slate-950 border border-slate-800 px-3 py-2 text-sm text-white"
                  />
                </div>
                <div>
                  <label className="block text-xs text-slate-300 mb-1">Mass Unit</label>
                  <select
                    value={orbMassUnit}
                    onChange={(e) => setOrbMassUnit(e.target.value)}
                    className="w-full rounded-lg bg-slate-950 border border-slate-800 px-3 py-2 text-sm text-white"
                  >
                    <option value="solar_mass">Solar Masses (M☉)</option>
                    <option value="earth_mass">Earth Masses (M⊕)</option>
                    <option value="kg">Kilograms (kg)</option>
                  </select>
                </div>
                <div>
                  <label className="block text-xs text-slate-300 mb-1">Semi-Major Axis</label>
                  <input
                    type="number"
                    step="any"
                    value={orbRadius}
                    onChange={(e) => setOrbRadius(e.target.value)}
                    className="w-full rounded-lg bg-slate-950 border border-slate-800 px-3 py-2 text-sm text-white"
                  />
                </div>
                <div>
                  <label className="block text-xs text-slate-300 mb-1">Distance Unit</label>
                  <select
                    value={orbRadiusUnit}
                    onChange={(e) => setOrbRadiusUnit(e.target.value)}
                    className="w-full rounded-lg bg-slate-950 border border-slate-800 px-3 py-2 text-sm text-white"
                  >
                    <option value="au">AU</option>
                    <option value="km">km</option>
                    <option value="earth_radius">Earth Radii (R⊕)</option>
                    <option value="m">Meters (m)</option>
                  </select>
                </div>
              </div>
              <button
                type="submit"
                disabled={loading}
                className="w-full rounded-lg bg-cyan-500 hover:bg-cyan-400 text-slate-950 font-semibold py-2 text-sm"
              >
                {loading ? "Computing..." : "Calculate Orbital Period"}
              </button>
            </form>
          )}

          {activeTab === "stellar" && (
            <form
              onSubmit={(e) => {
                e.preventDefault();
                void runCalculation("/api/physics/stellar", {
                  solve_for: stellarSolve,
                  radius_solar: Number(stRad),
                  temperature_k: Number(stTemp),
                  luminosity_solar: Number(stLum),
                });
              }}
              className="space-y-4"
            >
              <h2 className="font-display text-lg font-semibold text-white">
                Stellar Properties (Stefan–Boltzmann)
              </h2>
              <div>
                <label className="block text-xs text-slate-300 mb-1">Solve For</label>
                <select
                  value={stellarSolve}
                  onChange={(e) => setStellarSolve(e.target.value)}
                  className="w-full rounded-lg bg-slate-950 border border-slate-800 px-3 py-2 text-sm text-white"
                >
                  <option value="luminosity">Luminosity (from R, T_eff)</option>
                  <option value="radius">Radius (from L, T_eff)</option>
                  <option value="temperature">Temperature (from L, R)</option>
                </select>
              </div>
              <div className="grid grid-cols-3 gap-3">
                <div>
                  <label className="block text-xs text-slate-300 mb-1">Radius (R☉)</label>
                  <input
                    type="number"
                    step="any"
                    value={stRad}
                    onChange={(e) => setStRad(e.target.value)}
                    disabled={stellarSolve === "radius"}
                    className="w-full rounded-lg bg-slate-950 border border-slate-800 px-3 py-2 text-sm text-white disabled:opacity-40"
                  />
                </div>
                <div>
                  <label className="block text-xs text-slate-300 mb-1">T_eff (K)</label>
                  <input
                    type="number"
                    step="any"
                    value={stTemp}
                    onChange={(e) => setStTemp(e.target.value)}
                    disabled={stellarSolve === "temperature"}
                    className="w-full rounded-lg bg-slate-950 border border-slate-800 px-3 py-2 text-sm text-white disabled:opacity-40"
                  />
                </div>
                <div>
                  <label className="block text-xs text-slate-300 mb-1">Luminosity (L☉)</label>
                  <input
                    type="number"
                    step="any"
                    value={stLum}
                    onChange={(e) => setStLum(e.target.value)}
                    disabled={stellarSolve === "luminosity"}
                    className="w-full rounded-lg bg-slate-950 border border-slate-800 px-3 py-2 text-sm text-white disabled:opacity-40"
                  />
                </div>
              </div>
              <button
                type="submit"
                disabled={loading}
                className="w-full rounded-lg bg-cyan-500 hover:bg-cyan-400 text-slate-950 font-semibold py-2 text-sm"
              >
                {loading ? "Computing..." : "Solve Stellar Relation"}
              </button>
            </form>
          )}

          {activeTab === "exoplanet-temp" && (
            <form
              onSubmit={(e) => {
                e.preventDefault();
                void runCalculation("/api/physics/exoplanet-temperature", {
                  stellar_luminosity_solar: Number(eqLum),
                  orbital_distance_au: Number(eqDist),
                  bond_albedo: Number(eqAlbedo),
                  redistribution: eqRedist,
                });
              }}
              className="space-y-4"
            >
              <h2 className="font-display text-lg font-semibold text-white">
                Exoplanet Equilibrium Temperature
              </h2>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs text-slate-300 mb-1">Stellar Luminosity (L☉)</label>
                  <input
                    type="number"
                    step="any"
                    value={eqLum}
                    onChange={(e) => setEqLum(e.target.value)}
                    className="w-full rounded-lg bg-slate-950 border border-slate-800 px-3 py-2 text-sm text-white"
                  />
                </div>
                <div>
                  <label className="block text-xs text-slate-300 mb-1">Orbital Distance (AU)</label>
                  <input
                    type="number"
                    step="any"
                    value={eqDist}
                    onChange={(e) => setEqDist(e.target.value)}
                    className="w-full rounded-lg bg-slate-950 border border-slate-800 px-3 py-2 text-sm text-white"
                  />
                </div>
                <div>
                  <label className="block text-xs text-slate-300 mb-1">Bond Albedo (0–0.99)</label>
                  <input
                    type="number"
                    step="0.01"
                    value={eqAlbedo}
                    onChange={(e) => setEqAlbedo(e.target.value)}
                    className="w-full rounded-lg bg-slate-950 border border-slate-800 px-3 py-2 text-sm text-white"
                  />
                </div>
                <div>
                  <label className="block text-xs text-slate-300 mb-1">Heat Redistribution</label>
                  <select
                    value={eqRedist}
                    onChange={(e) => setEqRedist(e.target.value)}
                    className="w-full rounded-lg bg-slate-950 border border-slate-800 px-3 py-2 text-sm text-white"
                  >
                    <option value="full">Full (4π uniform)</option>
                    <option value="dayside">Dayside only (2π)</option>
                  </select>
                </div>
              </div>
              <button
                type="submit"
                disabled={loading}
                className="w-full rounded-lg bg-cyan-500 hover:bg-cyan-400 text-slate-950 font-semibold py-2 text-sm"
              >
                {loading ? "Computing..." : "Estimate Equilibrium Temperature"}
              </button>
            </form>
          )}

          {activeTab === "gw" && (
            <form
              onSubmit={(e) => {
                e.preventDefault();
                void runCalculation("/api/physics/gravitational-wave", {
                  mass_1_solar: Number(gwM1),
                  mass_2_solar: Number(gwM2),
                  luminosity_distance_mpc: Number(gwDist),
                  gw_frequency_hz: Number(gwFreq),
                });
              }}
              className="space-y-4"
            >
              <h2 className="font-display text-lg font-semibold text-white">
                Gravitational-Wave Binary Inspiral (Educational)
              </h2>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs text-slate-300 mb-1">Mass m₁ (M☉)</label>
                  <input
                    type="number"
                    step="any"
                    value={gwM1}
                    onChange={(e) => setGwM1(e.target.value)}
                    className="w-full rounded-lg bg-slate-950 border border-slate-800 px-3 py-2 text-sm text-white"
                  />
                </div>
                <div>
                  <label className="block text-xs text-slate-300 mb-1">Mass m₂ (M☉)</label>
                  <input
                    type="number"
                    step="any"
                    value={gwM2}
                    onChange={(e) => setGwM2(e.target.value)}
                    className="w-full rounded-lg bg-slate-950 border border-slate-800 px-3 py-2 text-sm text-white"
                  />
                </div>
                <div>
                  <label className="block text-xs text-slate-300 mb-1">Luminosity Dist. (Mpc)</label>
                  <input
                    type="number"
                    step="any"
                    value={gwDist}
                    onChange={(e) => setGwDist(e.target.value)}
                    className="w-full rounded-lg bg-slate-950 border border-slate-800 px-3 py-2 text-sm text-white"
                  />
                </div>
                <div>
                  <label className="block text-xs text-slate-300 mb-1">GW Frequency (Hz)</label>
                  <input
                    type="number"
                    step="any"
                    value={gwFreq}
                    onChange={(e) => setGwFreq(e.target.value)}
                    className="w-full rounded-lg bg-slate-950 border border-slate-800 px-3 py-2 text-sm text-white"
                  />
                </div>
              </div>
              <button
                type="submit"
                disabled={loading}
                className="w-full rounded-lg bg-cyan-500 hover:bg-cyan-400 text-slate-950 font-semibold py-2 text-sm"
              >
                {loading ? "Computing..." : "Compute Inspiral Parameters"}
              </button>
            </form>
          )}
        </div>

        {/* Deterministic Output Panel */}
        <div className="glass-panel rounded-xl p-5 space-y-4">
          <div className="text-xs font-semibold uppercase tracking-wider text-slate-400">
            Deterministic Output & Physical Model
          </div>

          {error && (
            <div className="rounded-lg border border-rose-500/40 bg-rose-950/30 p-3 text-sm text-rose-200">
              {error}
            </div>
          )}

          {!result && !error && (
            <div className="text-sm text-slate-400 py-8 text-center">
              Configure inputs on the left and run the calculation to view exact SI/astronomical outputs,
              equations, and model assumptions.
            </div>
          )}

          {result && (
            <div className="space-y-3 text-xs">
              <div className="rounded-lg bg-slate-950 border border-slate-800 p-3 font-mono text-cyan-300">
                {String(result.formula || "")}
              </div>
              {Boolean(result.substituted_values) && (
                <div className="rounded-lg bg-slate-950/70 border border-slate-800 p-2.5 font-mono text-slate-300 break-words">
                  {String(result.substituted_values)}
                </div>
              )}
              <p className="text-sm text-slate-200 leading-relaxed">{String(result.explanation || "")}</p>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-2 pt-2 border-t border-slate-800">
                {Object.entries(result)
                  .filter(
                    ([k, v]) =>
                      typeof v === "number" ||
                      (typeof v === "string" &&
                        !["calculator", "formula", "substituted_values", "explanation"].includes(k)),
                  )
                  .map(([k, v]) => (
                    <div key={k} className="rounded bg-slate-950/60 border border-slate-800/80 px-3 py-2">
                      <div className="text-slate-400 text-[11px]">{k.replaceAll("_", " ")}</div>
                      <div className="font-mono text-slate-100 text-xs mt-0.5">
                        {typeof v === "number"
                          ? Math.abs(v) >= 1e5 || (Math.abs(v) > 0 && Math.abs(v) < 1e-3)
                            ? v.toExponential(4)
                            : Number(v.toFixed(5)).toString()
                          : String(v)}
                      </div>
                    </div>
                  ))}
              </div>

              {Array.isArray(result.assumptions) && (
                <div className="pt-2 border-t border-slate-800">
                  <div className="font-semibold text-slate-300 mb-1">Model Assumptions</div>
                  <ul className="list-disc pl-4 space-y-1 text-slate-400">
                    {(result.assumptions as string[]).map((a, i) => (
                      <li key={i}>{a}</li>
                    ))}
                  </ul>
                </div>
              )}

              {Array.isArray(result.limitations) && (
                <div className="rounded-lg border border-amber-500/30 bg-amber-950/20 p-3 text-amber-200">
                  <div className="font-semibold mb-1">Limitations</div>
                  <ul className="list-disc pl-4 space-y-1">
                    {(result.limitations as string[]).map((l, i) => (
                      <li key={i}>{l}</li>
                    ))}
                  </ul>
                </div>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
