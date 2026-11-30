import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  Activity,
  ArrowRight,
  Atom,
  Bot,
  Clock,
  Globe2,
  Sparkles,
  Stars,
} from "lucide-react";
import { apiRequest } from "../api/client";
import { StatusBadge } from "../components/StatusBadge";
import { useAuth } from "../context/AuthContext";
import type {
  ExoplanetListResponse,
  GWEventListResponse,
  ResearchHistoryItem,
  SystemStatus,
} from "../types/api";

export function DashboardPage() {
  const { user } = useAuth();
  const [sysStatus, setSysStatus] = useState<SystemStatus | null>(null);
  const [exoplanets, setExoplanets] = useState<ExoplanetListResponse | null>(null);
  const [gwEvents, setGwEvents] = useState<GWEventListResponse | null>(null);
  const [history, setHistory] = useState<ResearchHistoryItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    async function load() {
      setLoading(true);
      setError(null);
      try {
        const [st, exo, gw] = await Promise.all([
          apiRequest<SystemStatus>("/api/system/status"),
          apiRequest<ExoplanetListResponse>("/api/exoplanets?page=1&page_size=4&sort_by=sy_dist&sort_dir=asc"),
          apiRequest<GWEventListResponse>("/api/gravitational-waves/events?page=1&page_size=4"),
        ]);
        if (!active) return;
        setSysStatus(st);
        setExoplanets(exo);
        setGwEvents(gw);

        if (user) {
          try {
            const hist = await apiRequest<ResearchHistoryItem[]>("/api/research/history");
            if (active) setHistory(hist.slice(0, 4));
          } catch {
            // Non-fatal
          }
        }
      } catch (err) {
        if (active) setError(err instanceof Error ? err.message : "Failed to load dashboard data.");
      } finally {
        if (active) setLoading(false);
      }
    }
    void load();
    return () => {
      active = false;
    };
  }, [user]);

  return (
    <div className="space-y-6">
      {/* Immersive Hero */}
      <section className="relative overflow-hidden rounded-2xl border border-slate-800/90 bg-gradient-to-br from-[#0c1430] via-[#090e22] to-[#120b29] p-6 sm:p-8">
        <div className="absolute -top-24 -right-24 h-64 w-64 rounded-full bg-cyan-500/10 blur-3xl pointer-events-none" />
        <div className="absolute -bottom-24 -left-24 h-64 w-64 rounded-full bg-violet-500/10 blur-3xl pointer-events-none" />

        <div className="relative z-10 flex flex-col lg:flex-row lg:items-center lg:justify-between gap-6">
          <div className="max-w-2xl space-y-3">
            <div className="inline-flex items-center gap-2 rounded-full border border-cyan-500/30 bg-cyan-500/10 px-3 py-1 text-xs font-medium text-cyan-200">
              <Sparkles className="h-3.5 w-3.5" />
              <span>Astrophysics Discovery & Agentic Computation Workbench</span>
            </div>
            <h1 className="font-display text-3xl sm:text-4xl font-bold tracking-tight text-white">
              Explore the Universe. Understand the Physics.
            </h1>
            <p className="text-slate-300 text-sm sm:text-base leading-relaxed">
              Query live NASA Exoplanet Archive, GWOSC gravitational-wave catalogs, and ESA Gaia
              astrometry. Run deterministic Astropy physics models and inspect every step of our
              LangGraph scientific research agent.
            </p>
            <div className="flex flex-wrap gap-3 pt-2">
              <Link
                to="/research"
                className="inline-flex items-center gap-2 rounded-lg bg-cyan-500 hover:bg-cyan-400 text-slate-950 font-semibold px-4 py-2 text-sm transition"
              >
                <Bot className="h-4 w-4" />
                <span>Launch AI Research</span>
              </Link>
              <Link
                to="/exoplanets"
                className="inline-flex items-center gap-2 rounded-lg border border-slate-700 hover:border-cyan-400/60 bg-slate-900/70 text-slate-200 px-4 py-2 text-sm transition"
              >
                <Globe2 className="h-4 w-4 text-cyan-300" />
                <span>3D Exoplanet Systems</span>
              </Link>
              <Link
                to="/physics"
                className="inline-flex items-center gap-2 rounded-lg border border-slate-700 hover:border-violet-400/60 bg-slate-900/70 text-slate-200 px-4 py-2 text-sm transition"
              >
                <Atom className="h-4 w-4 text-violet-300" />
                <span>Physics Lab</span>
              </Link>
            </div>
          </div>

          {/* Live Archive & AI Status */}
          <div className="glass-panel rounded-xl p-4 lg:w-80 space-y-2.5">
            <div className="flex items-center justify-between text-xs text-slate-400">
              <span className="font-semibold uppercase tracking-wider text-slate-300">
                System Telemetry
              </span>
              {sysStatus && <StatusBadge status={sysStatus.ai_mode} />}
            </div>
            {loading && !sysStatus ? (
              <div className="text-xs text-slate-400 py-3">Checking archive connections...</div>
            ) : sysStatus ? (
              <div className="space-y-2 text-xs">
                {sysStatus.integrations.map((item) => (
                  <div
                    key={item.name}
                    className="flex items-center justify-between gap-2 py-1 border-b border-slate-800/70 last:border-none"
                  >
                    <span className="text-slate-300 truncate">{item.name}</span>
                    <StatusBadge status={item.mode} />
                  </div>
                ))}
                <div className="flex items-center gap-1.5 text-[11px] text-slate-500 pt-1">
                  <Clock className="h-3 w-3" />
                  <span>Checked {new Date(sysStatus.timestamp).toLocaleTimeString()}</span>
                </div>
              </div>
            ) : null}
          </div>
        </div>
      </section>

      {error && (
        <div className="rounded-xl border border-rose-500/40 bg-rose-950/30 p-4 text-sm text-rose-200">
          {error}
        </div>
      )}

      {/* Real Retrieved Metrics Row */}
      <section className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="glass-panel rounded-xl p-4 space-y-1">
          <div className="text-xs text-slate-400">Exoplanets Retrieved</div>
          <div className="font-display text-2xl font-bold text-white">
            {exoplanets ? exoplanets.total : "—"}
          </div>
          <div className="text-[11px] text-slate-400 flex items-center justify-between">
            <span>{exoplanets?.source_status.replaceAll("_", " ") ?? "Loading"}</span>
            <Link to="/exoplanets" className="text-cyan-300 hover:underline">
              Explore
            </Link>
          </div>
        </div>

        <div className="glass-panel rounded-xl p-4 space-y-1">
          <div className="text-xs text-slate-400">GWTC Events Indexed</div>
          <div className="font-display text-2xl font-bold text-white">
            {gwEvents ? gwEvents.total : "—"}
          </div>
          <div className="text-[11px] text-slate-400 flex items-center justify-between">
            <span>{gwEvents?.source_status.replaceAll("_", " ") ?? "Loading"}</span>
            <Link to="/gravitational-waves" className="text-cyan-300 hover:underline">
              Observe
            </Link>
          </div>
        </div>

        <div className="glass-panel rounded-xl p-4 space-y-1">
          <div className="text-xs text-slate-400">Physics Engines Active</div>
          <div className="font-display text-2xl font-bold text-white">6 Models</div>
          <div className="text-[11px] text-slate-400 flex items-center justify-between">
            <span>Astropy & SciPy Deterministic</span>
            <Link to="/physics" className="text-cyan-300 hover:underline">
              Calculate
            </Link>
          </div>
        </div>

        <div className="glass-panel rounded-xl p-4 space-y-1">
          <div className="text-xs text-slate-400">AI Research Mode</div>
          <div className="font-display text-xl font-bold text-white">
            {sysStatus?.gemini_configured ? "Gemini + Tools" : "Deterministic"}
          </div>
          <div className="text-[11px] text-slate-400 flex items-center justify-between">
            <span>13 Validated Tools</span>
            <Link to="/research" className="text-cyan-300 hover:underline">
              Open Agent
            </Link>
          </div>
        </div>
      </section>

      {/* Featured Exoplanets + Recent GW Events */}
      <section className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="glass-panel rounded-xl p-5 space-y-4">
          <div className="flex items-center justify-between">
            <div>
              <h2 className="font-display font-semibold text-lg text-white flex items-center gap-2">
                <Globe2 className="h-4 w-4 text-cyan-400" />
                <span>Featured Confirmed Exoplanets</span>
              </h2>
              <p className="text-xs text-slate-400">
                Source: {exoplanets?.source ?? "NASA Exoplanet Archive"}
              </p>
            </div>
            <Link
              to="/exoplanets"
              className="text-xs text-cyan-300 hover:text-cyan-200 inline-flex items-center gap-1"
            >
              <span>View all</span>
              <ArrowRight className="h-3.5 w-3.5" />
            </Link>
          </div>

          <div className="space-y-2.5">
            {(exoplanets?.items ?? []).map((pl) => (
              <div
                key={pl.pl_name}
                className="flex items-center justify-between rounded-lg border border-slate-800/80 bg-slate-950/50 px-3.5 py-2.5 text-sm"
              >
                <div>
                  <div className="font-medium text-slate-100">{pl.pl_name}</div>
                  <div className="text-xs text-slate-400">
                    Host: {pl.hostname} · {pl.discoverymethod ?? "Unknown method"}
                  </div>
                </div>
                <div className="text-right font-mono text-xs text-slate-300">
                  <div>{pl.pl_rade !== null && pl.pl_rade !== undefined ? `${pl.pl_rade.toFixed(2)} R⊕` : "R: N/A"}</div>
                  <div className="text-slate-400">
                    {pl.sy_dist !== null && pl.sy_dist !== undefined ? `${pl.sy_dist.toFixed(1)} pc` : "d: N/A"}
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>

        <div className="glass-panel rounded-xl p-5 space-y-4">
          <div className="flex items-center justify-between">
            <div>
              <h2 className="font-display font-semibold text-lg text-white flex items-center gap-2">
                <Activity className="h-4 w-4 text-violet-400" />
                <span>Gravitational-Wave Catalog Events</span>
              </h2>
              <p className="text-xs text-slate-400">
                Source: {gwEvents?.source ?? "GWOSC Event API"}
              </p>
            </div>
            <Link
              to="/gravitational-waves"
              className="text-xs text-cyan-300 hover:text-cyan-200 inline-flex items-center gap-1"
            >
              <span>Observatory</span>
              <ArrowRight className="h-3.5 w-3.5" />
            </Link>
          </div>

          <div className="space-y-2.5">
            {(gwEvents?.items ?? []).map((ev) => (
              <div
                key={ev.event_id}
                className="flex items-center justify-between rounded-lg border border-slate-800/80 bg-slate-950/50 px-3.5 py-2.5 text-sm"
              >
                <div>
                  <div className="font-medium text-slate-100 flex items-center gap-2">
                    <span>{ev.common_name}</span>
                    {ev.classification && (
                      <span className="text-[10px] px-1.5 py-0.5 rounded bg-violet-500/15 text-violet-300 border border-violet-500/30">
                        {ev.classification}
                      </span>
                    )}
                  </div>
                  <div className="text-xs text-slate-400">
                    {ev.catalog} · Detectors: {ev.detectors.join(", ") || "N/A"}
                  </div>
                </div>
                <div className="text-right font-mono text-xs text-slate-300">
                  <div>
                    {ev.mass_1_source && ev.mass_2_source
                      ? `${ev.mass_1_source.toFixed(1)} + ${ev.mass_2_source.toFixed(1)} M☉`
                      : "Masses: N/A"}
                  </div>
                  <div className="text-slate-400">
                    {ev.luminosity_distance ? `${ev.luminosity_distance.toFixed(0)} Mpc` : "d_L: N/A"}
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Physics Experiments & Recent Research */}
      <section className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="glass-panel rounded-xl p-5 space-y-3">
          <h2 className="font-display font-semibold text-lg text-white flex items-center gap-2">
            <Stars className="h-4 w-4 text-cyan-400" />
            <span>Featured Physics & Star Modules</span>
          </h2>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 text-sm">
            <Link
              to="/physics"
              className="rounded-lg border border-slate-800 bg-slate-950/60 p-3.5 hover:border-cyan-500/40 transition"
            >
              <div className="font-medium text-slate-100">Schwarzschild Horizon</div>
              <p className="text-xs text-slate-400 mt-1">r_s = 2GM/c², photon sphere & ISCO</p>
            </Link>
            <Link
              to="/physics"
              className="rounded-lg border border-slate-800 bg-slate-950/60 p-3.5 hover:border-cyan-500/40 transition"
            >
              <div className="font-medium text-slate-100">Astropy Cosmology</div>
              <p className="text-xs text-slate-400 mt-1">Comoving, luminosity & lookback time</p>
            </Link>
            <Link
              to="/stars"
              className="rounded-lg border border-slate-800 bg-slate-950/60 p-3.5 hover:border-cyan-500/40 transition"
            >
              <div className="font-medium text-slate-100">ESA Gaia 3D Star Field</div>
              <p className="text-xs text-slate-400 mt-1">Parallax distances & astrometry</p>
            </Link>
            <Link
              to="/physics"
              className="rounded-lg border border-slate-800 bg-slate-950/60 p-3.5 hover:border-cyan-500/40 transition"
            >
              <div className="font-medium text-slate-100">Binary GW Inspiral</div>
              <p className="text-xs text-slate-400 mt-1">Chirp mass, strain & coalescence time</p>
            </Link>
          </div>
        </div>

        <div className="glass-panel rounded-xl p-5 space-y-3">
          <div className="flex items-center justify-between">
            <h2 className="font-display font-semibold text-lg text-white flex items-center gap-2">
              <Bot className="h-4 w-4 text-cyan-400" />
              <span>Recent Research Investigations</span>
            </h2>
            <Link to="/library" className="text-xs text-cyan-300 hover:underline">
              Research Library
            </Link>
          </div>
          {!user ? (
            <div className="rounded-lg border border-slate-800 bg-slate-950/50 p-4 text-xs text-slate-400 space-y-2">
              <p>Sign in or register an account in Settings to persist your AI research sessions and reports.</p>
              <Link
                to="/settings"
                className="inline-block text-cyan-300 hover:underline font-medium"
              >
                Go to Researcher Account &rarr;
              </Link>
            </div>
          ) : history.length === 0 ? (
            <div className="rounded-lg border border-slate-800 bg-slate-950/50 p-4 text-xs text-slate-400">
              No investigations saved yet. Ask a scientific question in the AI Research Workspace.
            </div>
          ) : (
            <div className="space-y-2">
              {history.map((item) => (
                <Link
                  key={item.id}
                  to={`/research?session=${item.id}`}
                  className="block rounded-lg border border-slate-800/80 bg-slate-950/50 px-3.5 py-2.5 hover:border-cyan-500/40 transition"
                >
                  <div className="flex items-center justify-between gap-2">
                    <span className="text-sm font-medium text-slate-100 truncate">{item.title}</span>
                    <StatusBadge status={item.ai_mode} />
                  </div>
                  <div className="text-xs text-slate-400 truncate mt-0.5">{item.question}</div>
                </Link>
              ))}
            </div>
          )}
        </div>
      </section>
    </div>
  );
}
