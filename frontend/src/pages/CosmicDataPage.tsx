import { useCallback, useEffect, useState } from "react";
import { Search } from "lucide-react";
import {
  CartesianGrid,
  ResponsiveContainer,
  Scatter,
  ScatterChart,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { apiRequest } from "../api/client";
import { StarField3D } from "../components/StarField3D";
import { StatusBadge } from "../components/StatusBadge";
import type { GaiaStarListResponse, GaiaStarRecord } from "../types/api";

export function CosmicDataPage() {
  const [search, setSearch] = useState("");
  const [maxMag, setMaxMag] = useState("12");
  const [minParallax, setMinParallax] = useState("5");
  const [limit, setLimit] = useState("60");
  const [resp, setResp] = useState<GaiaStarListResponse | null>(null);
  const [selectedStar, setSelectedStar] = useState<GaiaStarRecord | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadStars = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const params = new URLSearchParams();
      if (search.trim()) params.set("search", search.trim());
      if (maxMag) params.set("max_mag", maxMag);
      if (minParallax) params.set("min_parallax", minParallax);
      params.set("limit", limit);
      const data = await apiRequest<GaiaStarListResponse>(`/api/stars?${params.toString()}`);
      setResp(data);
      if (data.items.length > 0) setSelectedStar(data.items[0]);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load Gaia stars.");
    } finally {
      setLoading(false);
    }
  }, [search, maxMag, minParallax, limit]);

  useEffect(() => {
    void loadStars();
  }, [loadStars]);

  const scatterData = (resp?.items ?? [])
    .filter((s) => s.bp_rp !== null && s.bp_rp !== undefined && s.phot_g_mean_mag !== null)
    .map((s) => ({
      name: s.designation,
      bp_rp: s.bp_rp,
      mag: s.phot_g_mean_mag,
      dist: s.distance_pc,
    }));

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="font-display text-2xl sm:text-3xl font-bold text-white">
            Cosmic Data Explorer (ESA Gaia DR3)
          </h1>
          <p className="text-sm text-slate-400">
            Bounded astrometric star sample, parallax distance validity, color-magnitude distribution, and 3D star field.
          </p>
        </div>
        {resp && (
          <div className="flex items-center gap-2 text-xs text-slate-400">
            <StatusBadge status={resp.source_status} />
            <span>{resp.source}</span>
          </div>
        )}
      </div>

      {resp?.note && (
        <div className="rounded-lg border border-amber-500/30 bg-amber-950/20 px-4 py-2.5 text-xs text-amber-200">
          {resp.note}
        </div>
      )}

      {/* Filter Form */}
      <form
        onSubmit={(e) => {
          e.preventDefault();
          void loadStars();
        }}
        className="glass-panel rounded-xl p-4 grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-3"
      >
        <div className="relative">
          <Search className="h-4 w-4 text-slate-400 absolute left-3 top-2.5" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Source ID or star name..."
            aria-label="Search Gaia stars"
            className="w-full rounded-lg bg-slate-950 border border-slate-800 pl-9 pr-3 py-2 text-sm text-slate-100"
          />
        </div>
        <div>
          <label className="block text-[10px] text-slate-400 mb-0.5">Max G Magnitude</label>
          <input
            type="number"
            step="0.5"
            value={maxMag}
            onChange={(e) => setMaxMag(e.target.value)}
            className="w-full rounded-lg bg-slate-950 border border-slate-800 px-3 py-1.5 text-sm text-slate-100"
          />
        </div>
        <div>
          <label className="block text-[10px] text-slate-400 mb-0.5">Min Parallax (mas)</label>
          <input
            type="number"
            step="1"
            value={minParallax}
            onChange={(e) => setMinParallax(e.target.value)}
            className="w-full rounded-lg bg-slate-950 border border-slate-800 px-3 py-1.5 text-sm text-slate-100"
          />
        </div>
        <div>
          <label className="block text-[10px] text-slate-400 mb-0.5">Sample Limit (max 250)</label>
          <input
            type="number"
            min={10}
            max={250}
            value={limit}
            onChange={(e) => setLimit(e.target.value)}
            className="w-full rounded-lg bg-slate-950 border border-slate-800 px-3 py-1.5 text-sm text-slate-100"
          />
        </div>
        <button
          type="submit"
          className="self-end rounded-lg bg-cyan-500 hover:bg-cyan-400 text-slate-950 font-semibold text-sm px-4 py-2"
        >
          Query Gaia Sample
        </button>
      </form>

      {error && (
        <div className="rounded-lg border border-rose-500/40 bg-rose-950/30 p-3 text-sm text-rose-200">
          {error}
        </div>
      )}

      {/* 3D Star Field + Selected Star Details */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2">
          <StarField3D
            stars={resp?.items ?? []}
            selectedSourceId={selectedStar?.source_id}
            onSelectStar={setSelectedStar}
          />
        </div>

        <div className="space-y-6">
          <div className="glass-panel rounded-xl p-5 space-y-3">
            <div className="text-xs font-mono text-cyan-300">SELECTED GAIA SOURCE</div>
            {selectedStar ? (
              <>
                <h2 className="font-display text-lg font-bold text-white">
                  {selectedStar.designation}
                </h2>
                <div className="text-[11px] font-mono text-slate-400">
                  Source ID: {selectedStar.source_id}
                </div>
                <dl className="grid grid-cols-2 gap-2.5 text-xs pt-2 border-t border-slate-800">
                  <div>
                    <dt className="text-slate-400">RA / Dec (ICRS)</dt>
                    <dd className="font-mono text-slate-100">
                      {selectedStar.ra.toFixed(3)}°, {selectedStar.dec.toFixed(3)}°
                    </dd>
                  </div>
                  <div>
                    <dt className="text-slate-400">Parallax</dt>
                    <dd className="font-mono text-slate-100">
                      {selectedStar.parallax?.toFixed(2) ?? "—"} mas
                    </dd>
                  </div>
                  <div>
                    <dt className="text-slate-400">Distance Est.</dt>
                    <dd className="font-mono text-slate-100">
                      {selectedStar.distance_valid && selectedStar.distance_pc
                        ? `${selectedStar.distance_pc.toFixed(2)} pc`
                        : "Unreliable"}
                    </dd>
                  </div>
                  <div>
                    <dt className="text-slate-400">G Magnitude</dt>
                    <dd className="font-mono text-slate-100">
                      {selectedStar.phot_g_mean_mag?.toFixed(2) ?? "—"}
                    </dd>
                  </div>
                  <div>
                    <dt className="text-slate-400">Proper Motion</dt>
                    <dd className="font-mono text-slate-100">
                      {selectedStar.pmra?.toFixed(1) ?? "—"}, {selectedStar.pmdec?.toFixed(1) ?? "—"} mas/yr
                    </dd>
                  </div>
                  <div>
                    <dt className="text-slate-400">T_eff (GSP-Phot)</dt>
                    <dd className="font-mono text-slate-100">
                      {selectedStar.teff_gspphot ? `${selectedStar.teff_gspphot.toFixed(0)} K` : "—"}
                    </dd>
                  </div>
                </dl>
                <div className="text-[11px] text-slate-400 bg-slate-950/70 rounded p-2 border border-slate-800">
                  {selectedStar.distance_note}
                </div>
              </>
            ) : (
              <div className="text-xs text-slate-400">Select a star in the 3D view or table.</div>
            )}
          </div>

          {/* Color-Magnitude Distribution */}
          <div className="glass-panel rounded-xl p-4">
            <div className="text-xs font-semibold text-slate-200 mb-2">
              Color-Magnitude Distribution (BP-RP vs G mag)
            </div>
            <div className="h-44 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <ScatterChart>
                  <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                  <XAxis type="number" dataKey="bp_rp" name="BP-RP" stroke="#94a3b8" fontSize={10} />
                  <YAxis type="number" dataKey="mag" name="G mag" reversed stroke="#94a3b8" fontSize={10} />
                  <Tooltip
                    contentStyle={{ backgroundColor: "#0f172a", borderColor: "#334155", color: "#f8fafc" }}
                  />
                  <Scatter data={scatterData} fill="#38bdf8" />
                </ScatterChart>
              </ResponsiveContainer>
            </div>
          </div>
        </div>
      </div>

      {/* Table */}
      <div className="glass-panel rounded-xl overflow-x-auto">
        <table className="w-full text-left text-xs">
          <thead className="bg-slate-950/70 text-slate-400 border-b border-slate-800">
            <tr>
              <th className="px-4 py-2.5">Designation</th>
              <th className="px-4 py-2.5">RA (°)</th>
              <th className="px-4 py-2.5">Dec (°)</th>
              <th className="px-4 py-2.5">Parallax (mas)</th>
              <th className="px-4 py-2.5">Distance (pc)</th>
              <th className="px-4 py-2.5">G Mag</th>
              <th className="px-4 py-2.5">BP-RP</th>
              <th className="px-4 py-2.5">T_eff (K)</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-800/70">
            {loading ? (
              <tr>
                <td colSpan={8} className="px-4 py-6 text-center text-slate-400">
                  Querying ESA Gaia DR3 sample...
                </td>
              </tr>
            ) : (
              (resp?.items ?? []).map((s) => (
                <tr
                  key={s.source_id}
                  onClick={() => setSelectedStar(s)}
                  className={`cursor-pointer ${
                    selectedStar?.source_id === s.source_id ? "bg-cyan-500/10" : "hover:bg-slate-900/60"
                  }`}
                >
                  <td className="px-4 py-2 font-medium text-cyan-200">{s.designation}</td>
                  <td className="px-4 py-2 font-mono">{s.ra.toFixed(3)}</td>
                  <td className="px-4 py-2 font-mono">{s.dec.toFixed(3)}</td>
                  <td className="px-4 py-2 font-mono">{s.parallax?.toFixed(2) ?? "—"}</td>
                  <td className="px-4 py-2 font-mono">{s.distance_pc?.toFixed(2) ?? "—"}</td>
                  <td className="px-4 py-2 font-mono">{s.phot_g_mean_mag?.toFixed(2) ?? "—"}</td>
                  <td className="px-4 py-2 font-mono">{s.bp_rp?.toFixed(2) ?? "—"}</td>
                  <td className="px-4 py-2 font-mono">{s.teff_gspphot?.toFixed(0) ?? "—"}</td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}
