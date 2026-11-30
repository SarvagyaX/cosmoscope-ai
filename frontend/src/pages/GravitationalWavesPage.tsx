import { useCallback, useEffect, useState } from "react";
import { Activity, AlertTriangle, Search } from "lucide-react";
import {
  Area,
  AreaChart,
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { apiRequest } from "../api/client";
import { StatusBadge } from "../components/StatusBadge";
import type {
  GWEventListResponse,
  GWEventRecord,
  GWWaveformResponse,
} from "../types/api";

function fmtVal(v: number | null | undefined, digits = 1, unit = ""): string {
  if (v === null || v === undefined || Number.isNaN(v)) return "—";
  return `${v.toFixed(digits)}${unit ? ` ${unit}` : ""}`;
}

export function GravitationalWavesPage() {
  const [search, setSearch] = useState("");
  const [classification, setClassification] = useState("");
  const [eventsResp, setEventsResp] = useState<GWEventListResponse | null>(null);
  const [selectedEvent, setSelectedEvent] = useState<GWEventRecord | null>(null);
  const [compareEvent, setCompareEvent] = useState<GWEventRecord | null>(null);
  const [waveform, setWaveform] = useState<GWWaveformResponse | null>(null);
  const [detector, setDetector] = useState("H1");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadEvents = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const params = new URLSearchParams();
      if (search.trim()) params.set("search", search.trim());
      if (classification) params.set("classification", classification);
      params.set("page_size", "15");
      const res = await apiRequest<GWEventListResponse>(
        `/api/gravitational-waves/events?${params.toString()}`,
      );
      setEventsResp(res);
      if (res.items.length > 0 && !selectedEvent) {
        setSelectedEvent(res.items[0]);
        if (res.items.length > 1) {
          const second = res.items.find((e) => e.common_name === "GW170817") || res.items[1];
          setCompareEvent(second);
        }
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load GWOSC catalog.");
    } finally {
      setLoading(false);
    }
  }, [search, classification, selectedEvent]);

  useEffect(() => {
    void loadEvents();
  }, [loadEvents]);

  useEffect(() => {
    if (!selectedEvent) return;
    let active = true;
    async function loadWf() {
      try {
        const wf = await apiRequest<GWWaveformResponse>(
          `/api/gravitational-waves/events/${encodeURIComponent(selectedEvent!.common_name)}/waveform?detector=${encodeURIComponent(detector)}`,
        );
        if (active) setWaveform(wf);
      } catch {
        if (active) setWaveform(null);
      }
    }
    void loadWf();
    return () => {
      active = false;
    };
  }, [selectedEvent, detector]);

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="font-display text-2xl sm:text-3xl font-bold text-white">
            Gravitational Wave Observatory
          </h1>
          <p className="text-sm text-slate-400">
            GWOSC event catalog parameters, uncertainties, binary comparisons, and chirp waveform analysis.
          </p>
        </div>
        {eventsResp && (
          <div className="flex items-center gap-2 text-xs text-slate-400">
            <StatusBadge status={eventsResp.source_status} />
            <span>{eventsResp.source}</span>
          </div>
        )}
      </div>

      {eventsResp?.note && (
        <div className="rounded-lg border border-amber-500/30 bg-amber-950/20 px-4 py-2.5 text-xs text-amber-200">
          {eventsResp.note}
        </div>
      )}

      {/* Search Bar */}
      <form
        onSubmit={(e) => {
          e.preventDefault();
          void loadEvents();
        }}
        className="glass-panel rounded-xl p-4 flex flex-wrap gap-3"
      >
        <div className="relative flex-1 min-w-[200px]">
          <Search className="h-4 w-4 text-slate-400 absolute left-3 top-2.5" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search event (e.g. GW150914, GW170817, GW190521)..."
            aria-label="Search gravitational-wave events"
            className="w-full rounded-lg bg-slate-950 border border-slate-800 pl-9 pr-3 py-2 text-sm text-slate-100"
          />
        </div>
        <select
          value={classification}
          onChange={(e) => setClassification(e.target.value)}
          aria-label="Event classification"
          className="rounded-lg bg-slate-950 border border-slate-800 px-3 py-2 text-sm text-slate-200"
        >
          <option value="">All classes</option>
          <option value="BBH">Binary Black Hole (BBH)</option>
          <option value="BNS">Binary Neutron Star (BNS)</option>
          <option value="NSBH">Neutron Star–Black Hole (NSBH)</option>
        </select>
        <button
          type="submit"
          className="rounded-lg bg-cyan-500 hover:bg-cyan-400 text-slate-950 font-semibold text-sm px-4 py-2"
        >
          Search Catalog
        </button>
      </form>

      {error && (
        <div className="rounded-lg border border-rose-500/40 bg-rose-950/30 p-3 text-sm text-rose-200">
          {error}
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Event List */}
        <div className="glass-panel rounded-xl p-4 space-y-2.5 max-h-[540px] overflow-y-auto">
          <div className="text-xs font-semibold uppercase tracking-wider text-slate-400 px-1">
            Catalog Detections ({eventsResp?.total ?? 0})
          </div>
          {loading ? (
            <div className="text-xs text-slate-400 p-4">Loading GWOSC events...</div>
          ) : (
            (eventsResp?.items ?? []).map((ev) => {
              const active = selectedEvent?.event_id === ev.event_id;
              return (
                <div
                  key={ev.event_id}
                  onClick={() => setSelectedEvent(ev)}
                  className={`cursor-pointer rounded-lg border p-3 transition ${
                    active
                      ? "border-cyan-500/60 bg-cyan-500/10"
                      : "border-slate-800/80 bg-slate-950/50 hover:border-slate-700"
                  }`}
                >
                  <div className="flex items-center justify-between gap-2">
                    <span className="font-semibold text-sm text-white">{ev.common_name}</span>
                    {ev.classification && (
                      <span className="text-[10px] px-1.5 py-0.5 rounded bg-violet-500/15 text-violet-300 border border-violet-500/30">
                        {ev.classification}
                      </span>
                    )}
                  </div>
                  <div className="text-xs text-slate-400 mt-1 flex justify-between font-mono">
                    <span>
                      m1={fmtVal(ev.mass_1_source, 1)} / m2={fmtVal(ev.mass_2_source, 1)} M☉
                    </span>
                    <span>SNR {fmtVal(ev.network_matched_filter_snr, 1)}</span>
                  </div>
                  <button
                    type="button"
                    onClick={(e) => {
                      e.stopPropagation();
                      setCompareEvent(ev);
                    }}
                    className="mt-2 text-[11px] text-cyan-300 hover:underline"
                  >
                    Set as comparison target
                  </button>
                </div>
              );
            })
          )}
        </div>

        {/* Event Detail + Waveform */}
        <div className="lg:col-span-2 space-y-6">
          {selectedEvent && (
            <div className="glass-panel rounded-xl p-5 space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div>
                  <div className="text-xs font-mono text-violet-300">{selectedEvent.catalog}</div>
                  <h2 className="font-display text-xl font-bold text-white flex items-center gap-2">
                    <Activity className="h-5 w-5 text-cyan-400" />
                    <span>{selectedEvent.common_name}</span>
                  </h2>
                </div>
                <div className="text-xs font-mono text-slate-400">
                  {selectedEvent.utc_time || `GPS ${selectedEvent.gps_time ?? "—"}`}
                </div>
              </div>

              <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-xs">
                <div className="rounded-lg bg-slate-950/60 border border-slate-800 p-3">
                  <div className="text-slate-400">Primary Mass m₁</div>
                  <div className="font-mono text-sm text-white mt-0.5">
                    {fmtVal(selectedEvent.mass_1_source, 2, "M☉")}
                  </div>
                  {selectedEvent.mass_1_upper !== null && selectedEvent.mass_1_upper !== undefined && (
                    <div className="text-[10px] text-slate-500">
                      +{selectedEvent.mass_1_upper} / {selectedEvent.mass_1_lower}
                    </div>
                  )}
                </div>
                <div className="rounded-lg bg-slate-950/60 border border-slate-800 p-3">
                  <div className="text-slate-400">Secondary Mass m₂</div>
                  <div className="font-mono text-sm text-white mt-0.5">
                    {fmtVal(selectedEvent.mass_2_source, 2, "M☉")}
                  </div>
                  {selectedEvent.mass_2_upper !== null && selectedEvent.mass_2_upper !== undefined && (
                    <div className="text-[10px] text-slate-500">
                      +{selectedEvent.mass_2_upper} / {selectedEvent.mass_2_lower}
                    </div>
                  )}
                </div>
                <div className="rounded-lg bg-slate-950/60 border border-slate-800 p-3">
                  <div className="text-slate-400">Luminosity Distance</div>
                  <div className="font-mono text-sm text-white mt-0.5">
                    {fmtVal(selectedEvent.luminosity_distance, 0, "Mpc")}
                  </div>
                  <div className="text-[10px] text-slate-500">z ≈ {fmtVal(selectedEvent.redshift, 2)}</div>
                </div>
                <div className="rounded-lg bg-slate-950/60 border border-slate-800 p-3">
                  <div className="text-slate-400">Network SNR / Detectors</div>
                  <div className="font-mono text-sm text-white mt-0.5">
                    {fmtVal(selectedEvent.network_matched_filter_snr, 1)}
                  </div>
                  <div className="text-[10px] text-slate-500">
                    {selectedEvent.detectors.join(", ") || "—"}
                  </div>
                </div>
              </div>
            </div>
          )}

          {/* Waveform Analysis */}
          {waveform && (
            <div className="glass-panel rounded-xl p-5 space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div>
                  <div className="flex items-center gap-2">
                    <h3 className="font-display text-lg font-semibold text-white">
                      Strain & Frequency-Domain Analysis
                    </h3>
                    <StatusBadge
                      status={waveform.data_mode || (waveform.is_synthetic_educational ? "synthetic_educational" : "observed")}
                    />
                  </div>
                  <p className="text-xs text-slate-400 mt-0.5">{waveform.explanation}</p>
                </div>
                <select
                  value={detector}
                  onChange={(e) => setDetector(e.target.value)}
                  aria-label="Select detector"
                  className="rounded-lg bg-slate-950 border border-slate-800 px-3 py-1.5 text-xs text-slate-200"
                >
                  <option value="H1">LIGO Hanford (H1)</option>
                  <option value="L1">LIGO Livingston (L1)</option>
                  <option value="V1">Virgo (V1)</option>
                </select>
              </div>

              <div
                className={`flex items-start gap-2 rounded-lg border px-3 py-2 text-xs ${
                  waveform.is_synthetic_educational
                    ? "border-amber-500/30 bg-amber-950/20 text-amber-200"
                    : "border-emerald-500/30 bg-emerald-950/20 text-emerald-200"
                }`}
              >
                <AlertTriangle className="h-4 w-4 shrink-0 mt-0.5" />
                <div className="space-y-0.5">
                  <div>{waveform.provenance}</div>
                  {waveform.processing_applied && (
                    <div className="text-[11px] opacity-85">{waveform.processing_applied}</div>
                  )}
                  {waveform.source_url && (
                    <div className="text-[11px] font-mono opacity-85 break-all">
                      Source: {waveform.source_url}
                    </div>
                  )}
                </div>
              </div>

              <div className="grid grid-cols-1 xl:grid-cols-2 gap-4">
                <div>
                  <div className="text-xs text-slate-400 mb-1">
                    Time-Domain Strain h(t) [{waveform.strain_units}]
                  </div>
                  <div className="h-52 w-full">
                    <ResponsiveContainer width="100%" height="100%">
                      <LineChart data={waveform.time_series}>
                        <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                        <XAxis dataKey="time_s" stroke="#94a3b8" fontSize={10} unit="s" />
                        <YAxis stroke="#94a3b8" fontSize={10} tickFormatter={(v) => Number(v).toExponential(1)} />
                        <Tooltip
                          contentStyle={{ backgroundColor: "#0f172a", borderColor: "#334155", color: "#f8fafc" }}
                        />
                        <Line type="monotone" dataKey="strain" stroke="#38bdf8" dot={false} strokeWidth={1.6} />
                      </LineChart>
                    </ResponsiveContainer>
                  </div>
                </div>

                <div>
                  <div className="text-xs text-slate-400 mb-1">
                    FFT Frequency Spectrum |h̃(f)| [Hz]
                  </div>
                  <div className="h-52 w-full">
                    <ResponsiveContainer width="100%" height="100%">
                      <AreaChart data={waveform.frequency_spectrum}>
                        <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                        <XAxis dataKey="frequency_hz" stroke="#94a3b8" fontSize={10} unit="Hz" />
                        <YAxis stroke="#94a3b8" fontSize={10} tickFormatter={(v) => Number(v).toExponential(1)} />
                        <Tooltip
                          contentStyle={{ backgroundColor: "#0f172a", borderColor: "#334155", color: "#f8fafc" }}
                        />
                        <Area
                          type="monotone"
                          dataKey="amplitude"
                          stroke="#8b5cf6"
                          fill="#8b5cf6"
                          fillOpacity={0.25}
                        />
                      </AreaChart>
                    </ResponsiveContainer>
                  </div>
                </div>
              </div>
            </div>
          )}

          {/* Side-by-Side Event Comparison */}
          {selectedEvent && compareEvent && (
            <div className="glass-panel rounded-xl p-5 space-y-3">
              <h3 className="font-display text-base font-semibold text-white">
                Parameter Comparison: {selectedEvent.common_name} vs. {compareEvent.common_name}
              </h3>
              <div className="overflow-x-auto">
                <table className="w-full text-xs text-left">
                  <thead className="text-slate-400 border-b border-slate-800">
                    <tr>
                      <th className="py-2 pr-4">Parameter</th>
                      <th className="py-2 pr-4">{selectedEvent.common_name}</th>
                      <th className="py-2">{compareEvent.common_name}</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-800/70 font-mono">
                    <tr>
                      <td className="py-2 pr-4 font-sans text-slate-300">Classification</td>
                      <td className="py-2 pr-4">{selectedEvent.classification ?? "—"}</td>
                      <td className="py-2">{compareEvent.classification ?? "—"}</td>
                    </tr>
                    <tr>
                      <td className="py-2 pr-4 font-sans text-slate-300">Primary / Secondary Mass (M☉)</td>
                      <td className="py-2 pr-4">
                        {fmtVal(selectedEvent.mass_1_source, 2)} / {fmtVal(selectedEvent.mass_2_source, 2)}
                      </td>
                      <td className="py-2">
                        {fmtVal(compareEvent.mass_1_source, 2)} / {fmtVal(compareEvent.mass_2_source, 2)}
                      </td>
                    </tr>
                    <tr>
                      <td className="py-2 pr-4 font-sans text-slate-300">Chirp Mass (M☉)</td>
                      <td className="py-2 pr-4">{fmtVal(selectedEvent.chirp_mass_source, 2)}</td>
                      <td className="py-2">{fmtVal(compareEvent.chirp_mass_source, 2)}</td>
                    </tr>
                    <tr>
                      <td className="py-2 pr-4 font-sans text-slate-300">Luminosity Distance (Mpc)</td>
                      <td className="py-2 pr-4">{fmtVal(selectedEvent.luminosity_distance, 0)}</td>
                      <td className="py-2">{fmtVal(compareEvent.luminosity_distance, 0)}</td>
                    </tr>
                    <tr>
                      <td className="py-2 pr-4 font-sans text-slate-300">Network SNR</td>
                      <td className="py-2 pr-4">{fmtVal(selectedEvent.network_matched_filter_snr, 1)}</td>
                      <td className="py-2">{fmtVal(compareEvent.network_matched_filter_snr, 1)}</td>
                    </tr>
                  </tbody>
                </table>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
