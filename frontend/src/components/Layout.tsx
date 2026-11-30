import React, { useState } from "react";
import { NavLink } from "react-router-dom";
import {
  Activity,
  Atom,
  BookMarked,
  Bot,
  Compass,
  Globe2,
  Menu,
  Settings,
  Sparkles,
  Stars,
  X,
} from "lucide-react";
import { useAuth } from "../context/AuthContext";

const NAV_ITEMS = [
  { to: "/", label: "Universe Dashboard", icon: Compass },
  { to: "/exoplanets", label: "Exoplanet Explorer", icon: Globe2 },
  { to: "/gravitational-waves", label: "GW Observatory", icon: Activity },
  { to: "/stars", label: "Cosmic Data Explorer", icon: Stars },
  { to: "/physics", label: "Physics Laboratory", icon: Atom },
  { to: "/research", label: "AI Research Workspace", icon: Bot },
  { to: "/library", label: "Research Library", icon: BookMarked },
  { to: "/settings", label: "Settings", icon: Settings },
];

export function Layout({ children }: { children: React.ReactNode }) {
  const [mobileOpen, setMobileOpen] = useState(false);
  const { user } = useAuth();

  return (
    <div className="min-h-screen bg-[#050814] text-slate-100 cosmos-grid-bg flex">
      {/* Desktop Sidebar */}
      <aside className="hidden lg:flex lg:w-64 lg:flex-col lg:fixed lg:inset-y-0 border-r border-slate-800/80 bg-[#070b1a]/95 backdrop-blur-md z-30">
        <div className="px-5 py-5 border-b border-slate-800/80 flex items-center gap-3">
          <div className="h-9 w-9 rounded-lg bg-gradient-to-br from-cyan-500/20 to-violet-500/30 border border-cyan-400/30 flex items-center justify-center text-cyan-300">
            <Sparkles className="h-5 w-5" />
          </div>
          <div>
            <div className="font-display font-bold tracking-wide text-sm text-white">
              COSMOSCOPE AI
            </div>
            <div className="text-[11px] text-slate-400">Astrophysics Workbench</div>
          </div>
        </div>

        <nav aria-label="Primary Navigation" className="flex-1 px-3 py-4 space-y-1 overflow-y-auto">
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon;
            return (
              <NavLink
                key={item.to}
                to={item.to}
                end={item.to === "/"}
                className={({ isActive }) =>
                  `flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-colors ${
                    isActive
                      ? "bg-cyan-500/15 text-cyan-200 border border-cyan-500/30"
                      : "text-slate-400 hover:text-slate-100 hover:bg-slate-800/50 border border-transparent"
                  }`
                }
              >
                <Icon className="h-4 w-4 shrink-0" />
                <span>{item.label}</span>
              </NavLink>
            );
          })}
        </nav>

        <div className="p-4 border-t border-slate-800/80 text-xs">
          {user ? (
            <div className="rounded-lg bg-slate-900/80 border border-slate-800 p-3">
              <div className="font-medium text-slate-200 truncate">{user.full_name}</div>
              <div className="text-slate-400 truncate">{user.email}</div>
            </div>
          ) : (
            <NavLink
              to="/settings"
              className="block text-center rounded-lg border border-cyan-500/30 bg-cyan-500/10 py-2 text-cyan-200 hover:bg-cyan-500/20 transition-colors"
            >
              Sign in / Register
            </NavLink>
          )}
        </div>
      </aside>

      {/* Mobile Header + Drawer */}
      <div className="flex-1 lg:pl-64 flex flex-col min-w-0">
        <header className="lg:hidden sticky top-0 z-30 flex items-center justify-between px-4 py-3 border-b border-slate-800 bg-[#070b1a]/95 backdrop-blur-md">
          <div className="flex items-center gap-2.5">
            <Sparkles className="h-5 w-5 text-cyan-400" />
            <span className="font-display font-bold text-sm tracking-wide">COSMOSCOPE AI</span>
          </div>
          <button
            type="button"
            aria-label="Toggle navigation menu"
            onClick={() => setMobileOpen((prev) => !prev)}
            className="p-2 rounded-lg border border-slate-800 text-slate-300 hover:text-white"
          >
            {mobileOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
          </button>
        </header>

        {mobileOpen && (
          <div className="lg:hidden fixed inset-0 top-[53px] z-20 bg-[#050814]/95 backdrop-blur-md p-4 overflow-y-auto">
            <nav aria-label="Mobile Navigation" className="space-y-1.5">
              {NAV_ITEMS.map((item) => {
                const Icon = item.icon;
                return (
                  <NavLink
                    key={item.to}
                    to={item.to}
                    end={item.to === "/"}
                    onClick={() => setMobileOpen(false)}
                    className={({ isActive }) =>
                      `flex items-center gap-3 px-3.5 py-3 rounded-lg text-sm font-medium ${
                        isActive
                          ? "bg-cyan-500/15 text-cyan-200 border border-cyan-500/30"
                          : "text-slate-300 hover:bg-slate-800/60"
                      }`
                    }
                  >
                    <Icon className="h-4 w-4" />
                    <span>{item.label}</span>
                  </NavLink>
                );
              })}
            </nav>
          </div>
        )}

        <main className="flex-1 w-full max-w-[1440px] mx-auto px-4 sm:px-6 lg:px-8 py-6">
          {children}
        </main>
      </div>
    </div>
  );
}
