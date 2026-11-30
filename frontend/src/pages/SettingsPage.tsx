import { FormEvent, useEffect, useState } from "react";
import { LogOut, Settings as SettingsIcon, ShieldCheck } from "lucide-react";
import { apiRequest } from "../api/client";
import { StatusBadge } from "../components/StatusBadge";
import { useAuth } from "../context/AuthContext";
import type { SystemStatus, UserPreference } from "../types/api";

export function SettingsPage() {
  const { user, login, register, logout, refreshUser } = useAuth();
  const [authMode, setAuthMode] = useState<"login" | "register">("login");
  const [email, setEmail] = useState("");
  const [fullName, setFullName] = useState("");
  const [password, setPassword] = useState("");
  const [authMsg, setAuthMsg] = useState<string | null>(null);
  const [authErr, setAuthErr] = useState<string | null>(null);

  const [cosmoModel, setCosmoModel] = useState("Planck18");
  const [distUnit, setDistUnit] = useState("Mpc");
  const [massUnit, setMassUnit] = useState("solar_mass");
  const [gaiaLimit, setGaiaLimit] = useState("120");
  const [prefMsg, setPrefMsg] = useState<string | null>(null);

  const [sysStatus, setSysStatus] = useState<SystemStatus | null>(null);

  useEffect(() => {
    void apiRequest<SystemStatus>("/api/system/status")
      .then(setSysStatus)
      .catch(() => null);
  }, []);

  useEffect(() => {
    if (user?.preferences) {
      setCosmoModel(user.preferences.default_cosmology_model);
      setDistUnit(user.preferences.preferred_distance_unit);
      setMassUnit(user.preferences.preferred_mass_unit);
      setGaiaLimit(String(user.preferences.gaia_query_limit));
    }
  }, [user]);

  const handleAuthSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setAuthErr(null);
    setAuthMsg(null);
    try {
      if (authMode === "login") {
        await login(email, password);
        setAuthMsg("Signed in successfully.");
      } else {
        await register(email, fullName, password);
        setAuthMsg("Researcher account created and signed in.");
      }
      setPassword("");
    } catch (err) {
      setAuthErr(err instanceof Error ? err.message : "Authentication failed.");
    }
  };

  const handleSavePrefs = async (e: FormEvent) => {
    e.preventDefault();
    setPrefMsg(null);
    try {
      await apiRequest<UserPreference>("/api/preferences", {
        method: "PUT",
        body: JSON.stringify({
          default_cosmology_model: cosmoModel,
          preferred_distance_unit: distUnit,
          preferred_mass_unit: massUnit,
          gaia_query_limit: Number(gaiaLimit),
        }),
      });
      await refreshUser();
      setPrefMsg("Preferences saved.");
    } catch (err) {
      setPrefMsg(err instanceof Error ? err.message : "Failed to save preferences.");
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="font-display text-2xl sm:text-3xl font-bold text-white flex items-center gap-2.5">
          <SettingsIcon className="h-7 w-7 text-cyan-400" />
          <span>Settings & System Diagnostics</span>
        </h1>
        <p className="text-sm text-slate-400">
          Manage your researcher account, scientific calculation preferences, and inspect live integration health.
        </p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Account Panel */}
        <div className="glass-panel rounded-xl p-5 space-y-4">
          <h2 className="font-display text-lg font-semibold text-white flex items-center gap-2">
            <ShieldCheck className="h-5 w-5 text-cyan-400" />
            <span>Researcher Authentication</span>
          </h2>

          {user ? (
            <div className="space-y-4">
              <div className="rounded-lg border border-slate-800 bg-slate-950/70 p-4 text-sm">
                <div className="font-semibold text-white">{user.full_name}</div>
                <div className="text-slate-400 text-xs">{user.email}</div>
                <div className="text-[11px] text-emerald-300 mt-1">Authenticated JWT session active</div>
              </div>
              <button
                type="button"
                onClick={logout}
                className="inline-flex items-center gap-2 rounded-lg border border-slate-700 px-4 py-2 text-xs text-slate-200 hover:border-rose-500/50 hover:text-rose-200"
              >
                <LogOut className="h-4 w-4" />
                <span>Sign Out</span>
              </button>
            </div>
          ) : (
            <form onSubmit={(e) => void handleAuthSubmit(e)} className="space-y-3">
              <div className="flex gap-2">
                <button
                  type="button"
                  onClick={() => setAuthMode("login")}
                  className={`flex-1 rounded-lg py-1.5 text-xs font-medium border ${
                    authMode === "login"
                      ? "bg-cyan-500/15 border-cyan-500/40 text-cyan-200"
                      : "border-slate-800 text-slate-400"
                  }`}
                >
                  Sign In
                </button>
                <button
                  type="button"
                  onClick={() => setAuthMode("register")}
                  className={`flex-1 rounded-lg py-1.5 text-xs font-medium border ${
                    authMode === "register"
                      ? "bg-cyan-500/15 border-cyan-500/40 text-cyan-200"
                      : "border-slate-800 text-slate-400"
                  }`}
                >
                  Create Account
                </button>
              </div>

              {authMode === "register" && (
                <input
                  type="text"
                  required
                  value={fullName}
                  onChange={(e) => setFullName(e.target.value)}
                  placeholder="Full Name (e.g. Dr. Elena Vance)"
                  className="w-full rounded-lg bg-slate-950 border border-slate-800 px-3 py-2 text-sm text-white"
                />
              )}
              <input
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="Email address"
                className="w-full rounded-lg bg-slate-950 border border-slate-800 px-3 py-2 text-sm text-white"
              />
              <input
                type="password"
                required
                minLength={8}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="Password (min 8 chars)"
                className="w-full rounded-lg bg-slate-950 border border-slate-800 px-3 py-2 text-sm text-white"
              />
              {authErr && <div className="text-xs text-rose-300">{authErr}</div>}
              {authMsg && <div className="text-xs text-emerald-300">{authMsg}</div>}
              <button
                type="submit"
                className="w-full rounded-lg bg-cyan-500 hover:bg-cyan-400 text-slate-950 font-semibold py-2 text-sm"
              >
                {authMode === "login" ? "Sign In" : "Register Researcher Account"}
              </button>
            </form>
          )}
        </div>

        {/* Scientific Preferences */}
        <div className="glass-panel rounded-xl p-5 space-y-4">
          <h2 className="font-display text-lg font-semibold text-white">Scientific Preferences</h2>
          <form onSubmit={(e) => void handleSavePrefs(e)} className="space-y-3 text-xs">
            <div>
              <label className="block text-slate-400 mb-1">Default Cosmology Model</label>
              <select
                value={cosmoModel}
                onChange={(e) => setCosmoModel(e.target.value)}
                disabled={!user}
                className="w-full rounded-lg bg-slate-950 border border-slate-800 px-3 py-2 text-sm text-white disabled:opacity-40"
              >
                <option value="Planck18">Planck18</option>
                <option value="Planck15">Planck15</option>
                <option value="WMAP9">WMAP9</option>
              </select>
            </div>
            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="block text-slate-400 mb-1">Preferred Distance Unit</label>
                <select
                  value={distUnit}
                  onChange={(e) => setDistUnit(e.target.value)}
                  disabled={!user}
                  className="w-full rounded-lg bg-slate-950 border border-slate-800 px-3 py-2 text-sm text-white disabled:opacity-40"
                >
                  <option value="Mpc">Mpc</option>
                  <option value="Gpc">Gpc</option>
                  <option value="pc">pc</option>
                  <option value="ly">ly</option>
                </select>
              </div>
              <div>
                <label className="block text-slate-400 mb-1">Gaia Sample Limit</label>
                <input
                  type="number"
                  min={20}
                  max={300}
                  value={gaiaLimit}
                  onChange={(e) => setGaiaLimit(e.target.value)}
                  disabled={!user}
                  className="w-full rounded-lg bg-slate-950 border border-slate-800 px-3 py-2 text-sm text-white disabled:opacity-40"
                />
              </div>
            </div>
            {prefMsg && <div className="text-emerald-300">{prefMsg}</div>}
            <button
              type="submit"
              disabled={!user}
              className="rounded-lg bg-violet-500/20 border border-violet-500/40 text-violet-200 px-4 py-2 text-xs font-medium hover:bg-violet-500/30 disabled:opacity-40"
            >
              Save Preferences
            </button>
          </form>
        </div>
      </div>

      {/* System Diagnostics */}
      {sysStatus && (
        <div className="glass-panel rounded-xl p-5 space-y-3">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h2 className="font-display text-lg font-semibold text-white">
              Live Data & AI Mode Diagnostics
            </h2>
            <div className="flex items-center gap-2">
              <StatusBadge status={sysStatus.database_status} label={`DB: ${sysStatus.database_dialect}`} />
              <StatusBadge status={sysStatus.ai_mode} />
            </div>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-3 text-xs">
            {sysStatus.integrations.map((item) => (
              <div key={item.name} className="rounded-lg bg-slate-950/70 border border-slate-800 p-3 space-y-1">
                <div className="flex items-center justify-between gap-2">
                  <span className="font-medium text-slate-200">{item.name}</span>
                  <StatusBadge status={item.mode} />
                </div>
                <div className="text-slate-400">{item.detail}</div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
