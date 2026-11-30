import { useCallback, useEffect, useState } from "react";
import { ArrowUpDown, GitCompare, Search } from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { apiRequest } from "../api/client";
import { PlanetSystem3D } from "../components/PlanetSystem3D";
import { StatusBadge } from "../components/StatusBadge";
import type {
  ExoplanetCompareResponse,
  ExoplanetDetailResponse,
  ExoplanetListResponse,
  ExoplanetRecord,
} from "../types/api";

function fmt(val: number | null | undefined, digits = 2, unit = ""): string {
  if (val === null || val === undefined || Number.isNaN(val)) return "—";
  return `${val.toFixed(digits)}${unit ? ` ${unit}` : ""}`;
}

export function ExoplanetsPage() {
  const [search, setSearch] = useState("");
  const [method, setMethod] = useState("");
  const [year, setYear] = useState("");
  const [sortBy, setSortBy] = useState("pl_name");
  const [sortDir, setSortDir] = useState<"asc" | "desc">("asc");
  const [page, setPage] = useState(1);

  const [listResp, setListResp] = useState<ExoplanetListResponse | null>(null);
  const [detail, setDetail] = useState<ExoplanetDetailResponse | null>(null);
  const [selectedForCompare, setSelectedForCompare] = useState<string[]>([
    "TRAPPIST-1 e",
    "Kepler-186 f",
  ]);
  const [compareResp, setCompareResp] = useState<ExoplanetCompareResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const fetchPlanets = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const params = new URLSearchParams();
      if (search.trim()) params.set("search", search.trim());
      if (method) params.set("method", method);
      if (year.trim()) params.set("year", year.trim());
      params.set("sort_by", sortBy);
      params.set("sort_dir", sortDir);
      params.set("page", String(page));
      params.set("page_size", "12");
      const res = await apiRequest<ExoplanetListResponse>(`/api/exoplanets?${params.toString()}`);
      setListResp(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load exoplanets.");
    } finally {
      setLoading(false);
    }
  }, [search, method, year, sortBy, sortDir, page]);

  useEffect(() => {
    void fetchPlanets();
  }, [fetchPlanets]);

  const loadDetail = useCallback(async (planetName: string) => {
    try {
      const res = await apiRequest<ExoplanetDetailResponse>(
        `/api/exoplanets/${encodeURIComponent(planetName)}`,
      );
      setDetail(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load planet details.");
    }
  }, []);

  useEffect(() => {
    void loadDetail("TRAPPIST-1 e");
  }, [loadDetail]);

  const runComparison = async () => {
    if (selectedForCompare.length < 2) return;
    try {
      const res = await apiRequest<ExoplanetCompareResponse>("/api/exoplanets/compare", {
        method: "POST",
        body: JSON.stringify({ planet_names: selectedForCompare }),
      });
      setCompareResp(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Comparison failed.");
    }
  };

  const toggleCompare = (name: string) => {
    setSelectedForCompare((prev) =>
      prev.includes(name) ? prev.filter((n) => n !== name) : prev.length < 5 ? [...prev, name] : prev,
    );
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="font-display text-2xl sm:text-3xl font-bold text-white">
            Exoplanet Explorer
          </h1>
          <p className="text-sm text-slate-400">
            NASA Exoplanet Archive TAP (<code className="font-mono text-cyan-300">pscomppars</code>)
            with 3D planetary system models and missing-value honesty.
          </p>
        </div>
        {listResp && (
          <div className="flex items-center gap-2 text-xs text-slate-400">
            <StatusBadge status={listResp.source_status} />
            <span>{listResp.source}</span>
          </div>
        )}
      </div>

      {listResp?.note && (
        <div className="rounded-lg border border-amber-500/30 bg-amber-950/20 px-4 py-2.5 text-xs text-amber-200">
          {listResp.note}
        </div>
      )}

      {/* Search & Filters */}
      <form
        onSubmit={(e) => {
          e.preventDefault();
          setPage(1);
          void fetchPlanets();
        }}
        className="glass-panel rounded-xl p-4 grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-6 gap-3"
      >
        <div className="lg:col-span-2 relative">
          <Search className="h-4 w-4 text-slate-400 absolute left-3 top-2.5" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search planet or host star..."
            aria-label="Search exoplanets"
            className="w-full rounded-lg bg-slate-950 border border-slate-800 pl-9 pr-3 py-2 text-sm text-slate-100 focus:outline-none focus:border-cyan-500"
          />
        </div>
        <select
          value={method}
          onChange={(e) => {
            setMethod(e.target.value);
            setPage(1);
          }}
          aria-label="Discovery method"
          className="rounded-lg bg-slate-950 border border-slate-800 px-3 py-2 text-sm text-slate-200"
        >
          <option value="">All methods</option>
          <option value="Transit">Transit</option>
          <option value="Radial Velocity">Radial Velocity</option>
          <option value="Microlensing">Microlensing</option>
          <option value="Imaging">Imaging</option>
        </select>
        <input
          type="number"
          value={year}
          onChange={(e) => setYear(e.target.value)}
          placeholder="Disc. year (e.g. 2017)"
          aria-label="Discovery year"
          className="rounded-lg bg-slate-950 border border-slate-800 px-3 py-2 text-sm text-slate-200"
        />
        <div className="flex gap-2">
          <select
            value={sortBy}
            onChange={(e) => setSortBy(e.target.value)}
            aria-label="Sort by"
            className="flex-1 rounded-lg bg-slate-950 border border-slate-800 px-2.5 py-2 text-sm text-slate-200"
          >
            <option value="pl_name">Name</option>
            <option value="pl_rade">Radius</option>
            <option value="pl_bmasse">Mass</option>
            <option value="pl_orbper">Period</option>
            <option value="sy_dist">Distance</option>
          </select>
          <button
            type="button"
            onClick={() => setSortDir((d) => (d === "asc" ? "desc" : "asc"))}
            title="Toggle sort direction"
            className="px-2.5 rounded-lg border border-slate-800 bg-slate-950 text-slate-300 hover:text-white"
          >
            <ArrowUpDown className="h-4 w-4" />
          </button>
        </div>
        <button
          type="submit"
          className="rounded-lg bg-cyan-500 hover:bg-cyan-400 text-slate-950 font-semibold text-sm px-4 py-2 transition"
        >
          Apply Filters
        </button>
      </form>

      {error && (
        <div className="rounded-lg border border-rose-500/40 bg-rose-950/30 p-3 text-sm text-rose-200">
          {error}
        </div>
      )}

      {/* 3D System & Selected Planet Details */}
      {detail && (
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          <div className="lg:col-span-2">
            <PlanetSystem3D
              systemPlanets={detail.system_planets}
              selectedPlanetName={detail.planet.pl_name}
              onSelectPlanet={(pl: ExoplanetRecord) => void loadDetail(pl.pl_name)}
            />
          </div>
          <div className="glass-panel rounded-xl p-5 space-y-4">
            <div>
              <div className="text-xs text-cyan-300 font-mono">SELECTED EXOPLANET</div>
              <h2 className="font-display text-xl font-bold text-white">{detail.planet.pl_name}</h2>
              <p className="text-xs text-slate-400">
                Host: {detail.planet.hostname} · {detail.system_planets.length} known planet(s) in system
              </p>
            </div>
            <dl className="grid grid-cols-2 gap-x-4 gap-y-2.5 text-xs border-t border-slate-800 pt-3">
              <div>
                <dt className="text-slate-400">Radius</dt>
                <dd className="font-mono text-slate-100">{fmt(detail.planet.pl_rade, 3, "R⊕")}</dd>
              </div>
              <div>
                <dt className="text-slate-400">Mass / M·sin(i)</dt>
                <dd className="font-mono text-slate-100">{fmt(detail.planet.pl_bmasse, 3, "M⊕")}</dd>
              </div>
              <div>
                <dt className="text-slate-400">Orbital Period</dt>
                <dd className="font-mono text-slate-100">{fmt(detail.planet.pl_orbper, 3, "days")}</dd>
              </div>
              <div>
                <dt className="text-slate-400">Semi-Major Axis</dt>
                <dd className="font-mono text-slate-100">{fmt(detail.planet.pl_orbsmax, 4, "AU")}</dd>
              </div>
              <div>
                <dt className="text-slate-400">Eccentricity</dt>
                <dd className="font-mono text-slate-100">{fmt(detail.planet.pl_orbeccen, 4)}</dd>
              </div>
              <div>
                <dt className="text-slate-400">Eq. Temperature</dt>
                <dd className="font-mono text-slate-100">{fmt(detail.planet.pl_eqt, 0, "K")}</dd>
              </div>
              <div>
                <dt className="text-slate-400">Stellar Temp</dt>
                <dd className="font-mono text-slate-100">{fmt(detail.planet.st_teff, 0, "K")}</dd>
              </div>
              <div>
                <dt className="text-slate-400">System Distance</dt>
                <dd className="font-mono text-slate-100">{fmt(detail.planet.sy_dist, 2, "pc")}</dd>
              </div>
              <div>
                <dt className="text-slate-400">Method</dt>
                <dd className="text-slate-100">{detail.planet.discoverymethod ?? "—"}</dd>
              </div>
              <div>
                <dt className="text-slate-400">Discovery Year</dt>
                <dd className="font-mono text-slate-100">{detail.planet.disc_year ?? "—"}</dd>
              </div>
            </dl>
          </div>
        </div>
      )}

      {/* Catalog Table */}
      <div className="glass-panel rounded-xl overflow-hidden">
        <div className="flex flex-wrap items-center justify-between gap-3 px-4 py-3 border-b border-slate-800">
          <div className="text-sm font-medium text-slate-200">
            Confirmed Exoplanets ({listResp?.total ?? 0})
          </div>
          <div className="flex items-center gap-2">
            <span className="text-xs text-slate-400">
              Compare Queue ({selectedForCompare.length}): {selectedForCompare.join(", ")}
            </span>
            <button
              type="button"
              onClick={() => void runComparison()}
              disabled={selectedForCompare.length < 2}
              className="inline-flex items-center gap-1.5 rounded-lg bg-violet-500/20 border border-violet-500/40 text-violet-200 px-3 py-1.5 text-xs font-medium hover:bg-violet-500/30 disabled:opacity-40"
            >
              <GitCompare className="h-3.5 w-3.5" />
              <span>Compare Selected</span>
            </button>
          </div>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-950/70 text-slate-400 border-b border-slate-800">
              <tr>
                <th className="px-4 py-2.5">Compare</th>
                <th className="px-4 py-2.5">Planet</th>
                <th className="px-4 py-2.5">Host Star</th>
                <th className="px-4 py-2.5">Method</th>
                <th className="px-4 py-2.5">Year</th>
                <th className="px-4 py-2.5">Radius (R⊕)</th>
                <th className="px-4 py-2.5">Mass (M⊕)</th>
                <th className="px-4 py-2.5">Period (d)</th>
                <th className="px-4 py-2.5">T_eq (K)</th>
                <th className="px-4 py-2.5">Dist (pc)</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/70">
              {loading ? (
                <tr>
                  <td colSpan={10} className="px-4 py-8 text-center text-slate-400">
                    Querying NASA Exoplanet Archive...
                  </td>
                </tr>
              ) : (listResp?.items ?? []).length === 0 ? (
                <tr>
                  <td colSpan={10} className="px-4 py-8 text-center text-slate-400">
                    No confirmed exoplanets matched your filters.
                  </td>
                </tr>
              ) : (
                listResp!.items.map((pl) => {
                  const inCompare = selectedForCompare.includes(pl.pl_name);
                  const isActive = detail?.planet.pl_name === pl.pl_name;
                  return (
                    <tr
                      key={pl.pl_name}
                      onClick={() => void loadDetail(pl.pl_name)}
                      className={`cursor-pointer transition ${
                        isActive ? "bg-cyan-500/10" : "hover:bg-slate-900/60"
                      }`}
                    >
                      <td className="px-4 py-2.5" onClick={(e) => e.stopPropagation()}>
                        <input
                          type="checkbox"
                          checked={inCompare}
                          onChange={() => toggleCompare(pl.pl_name)}
                          aria-label={`Select ${pl.pl_name} for comparison`}
                        />
                      </td>
                      <td className="px-4 py-2.5 font-medium text-cyan-200">{pl.pl_name}</td>
                      <td className="px-4 py-2.5 text-slate-300">{pl.hostname}</td>
                      <td className="px-4 py-2.5 text-slate-300">{pl.discoverymethod ?? "—"}</td>
                      <td className="px-4 py-2.5 font-mono text-slate-300">{pl.disc_year ?? "—"}</td>
                      <td className="px-4 py-2.5 font-mono text-slate-200">{fmt(pl.pl_rade, 2)}</td>
                      <td className="px-4 py-2.5 font-mono text-slate-200">{fmt(pl.pl_bmasse, 2)}</td>
                      <td className="px-4 py-2.5 font-mono text-slate-200">{fmt(pl.pl_orbper, 2)}</td>
                      <td className="px-4 py-2.5 font-mono text-slate-200">{fmt(pl.pl_eqt, 0)}</td>
                      <td className="px-4 py-2.5 font-mono text-slate-200">{fmt(pl.sy_dist, 1)}</td>
                    </tr>
                  );
                })
              )}
            </tbody>
          </table>
        </div>

        <div className="flex items-center justify-between px-4 py-3 border-t border-slate-800 text-xs text-slate-400">
          <span>Page {page}</span>
          <div className="flex gap-2">
            <button
              type="button"
              disabled={page <= 1}
              onClick={() => setPage((p) => Math.max(1, p - 1))}
              className="px-3 py-1 rounded border border-slate-700 disabled:opacity-40 hover:text-white"
            >
              Previous
            </button>
            <button
              type="button"
              disabled={!listResp || listResp.items.length < 12}
              onClick={() => setPage((p) => p + 1)}
              className="px-3 py-1 rounded border border-slate-700 disabled:opacity-40 hover:text-white"
            >
              Next
            </button>
          </div>
        </div>
      </div>

      {/* Side-by-Side Comparison */}
      {compareResp && (
        <div className="glass-panel rounded-xl p-5 space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="font-display text-lg font-semibold text-white">
              Multi-Planet Parameter Comparison
            </h2>
            <StatusBadge status={compareResp.source_status} />
          </div>
          <div className="h-64 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={compareResp.planets}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                <XAxis dataKey="pl_name" stroke="#94a3b8" fontSize={12} />
                <YAxis stroke="#94a3b8" fontSize={12} />
                <Tooltip
                  contentStyle={{ backgroundColor: "#0f172a", borderColor: "#334155", color: "#f8fafc" }}
                />
                <Bar dataKey="pl_rade" name="Radius (R⊕)" fill="#38bdf8" />
                <Bar dataKey="pl_eqt" name="Eq. Temp (K)" fill="#8b5cf6" />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      )}
    </div>
  );
}
