import { useCallback, useEffect, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import {
  BookmarkPlus,
  Bot,
  CheckCircle2,
  ChevronDown,
  ChevronRight,
  Download,
  FileText,
  Loader2,
  Plus,
  Send,
  Wrench,
} from "lucide-react";
import { apiRequest, downloadResearchReport } from "../api/client";
import { MarkdownBlock } from "../components/MarkdownBlock";
import { StatusBadge } from "../components/StatusBadge";
import { useAuth } from "../context/AuthContext";
import type { ResearchHistoryItem, ResearchSession } from "../types/api";

const EXAMPLE_QUERIES = [
  "Compare GW150914 and GW170817.",
  "Find exoplanets with radius under 2 Earth radii and period under 30 days.",
  "Explain the difference between luminosity distance and comoving distance at z=1.5.",
  "Calculate the Schwarzschild radius of a 10 solar mass black hole.",
  "Explain the physical significance of a gravitational-wave chirp for GW150914.",
  "Compare TRAPPIST-1 e and Kepler-186 f.",
];

export function ResearchWorkspacePage() {
  const { user } = useAuth();
  const [searchParams, setSearchParams] = useSearchParams();
  const [history, setHistory] = useState<ResearchHistoryItem[]>([]);
  const [activeSession, setActiveSession] = useState<ResearchSession | null>(null);
  const [question, setQuestion] = useState("");
  const [running, setRunning] = useState(false);
  const [saving, setSaving] = useState(false);
  const [saveSuccess, setSaveSuccess] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [expandedTools, setExpandedTools] = useState<Record<string, boolean>>({});

  const loadHistory = useCallback(async () => {
    if (!user) return;
    try {
      const list = await apiRequest<ResearchHistoryItem[]>("/api/research/history");
      setHistory(list);
    } catch {
      // ignore
    }
  }, [user]);

  const loadSession = useCallback(async (id: string) => {
    try {
      const s = await apiRequest<ResearchSession>(`/api/research/${encodeURIComponent(id)}`);
      setActiveSession(s);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load research session.");
    }
  }, []);

  useEffect(() => {
    void loadHistory();
  }, [loadHistory]);

  useEffect(() => {
    const sid = searchParams.get("session");
    if (sid && user && activeSession?.id !== sid) {
      void loadSession(sid);
    }
  }, [searchParams, user, activeSession?.id, loadSession]);

  const handleRun = async (promptText?: string) => {
    const q = (promptText ?? question).trim();
    if (!q || running) return;
    setRunning(true);
    setError(null);
    setSaveSuccess(null);
    try {
      const res = await apiRequest<ResearchSession>("/api/research/run", {
        method: "POST",
        body: JSON.stringify({
          question: q,
          session_id: activeSession?.id ?? null,
        }),
      });
      setActiveSession(res);
      setQuestion("");
      setSearchParams({ session: res.id });
      await loadHistory();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Research execution failed.");
    } finally {
      setRunning(false);
    }
  };

  const handleSaveToLibrary = async () => {
    if (!activeSession) return;
    setSaving(true);
    setSaveSuccess(null);
    try {
      await apiRequest("/api/research/saved", {
        method: "POST",
        body: JSON.stringify({
          session_id: activeSession.id,
          title: activeSession.title,
          notes: activeSession.summary,
          tags: [activeSession.task_type, activeSession.ai_mode],
        }),
      });
      setSaveSuccess("Saved to Research Library.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to save investigation.");
    } finally {
      setSaving(false);
    }
  };

  if (!user) {
    return (
      <div className="glass-panel rounded-2xl p-8 max-w-xl mx-auto text-center space-y-4 my-10">
        <Bot className="h-10 w-10 text-cyan-400 mx-auto" />
        <h1 className="font-display text-2xl font-bold text-white">AI Research Workspace</h1>
        <p className="text-sm text-slate-300">
          Sign in or register a researcher account to run LangGraph astrophysics investigations,
          inspect tool executions, save findings, and export Markdown/PDF reports.
        </p>
        <Link
          to="/settings"
          className="inline-flex items-center justify-center rounded-lg bg-cyan-500 hover:bg-cyan-400 text-slate-950 font-semibold px-5 py-2.5 text-sm"
        >
          Sign In / Create Account in Settings
        </Link>
      </div>
    );
  }

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="font-display text-2xl font-bold text-white flex items-center gap-2">
            <Bot className="h-6 w-6 text-cyan-400" />
            <span>AI Research Workspace</span>
          </h1>
          <p className="text-xs text-slate-400">
            LangGraph bounded workflow across 13 validated astrophysics tools.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          {activeSession && <StatusBadge status={activeSession.ai_mode} />}
          <button
            type="button"
            onClick={() => {
              setActiveSession(null);
              setSearchParams({});
              setSaveSuccess(null);
            }}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-700 bg-slate-900 px-3 py-1.5 text-xs text-slate-200 hover:border-cyan-500"
          >
            <Plus className="h-3.5 w-3.5" />
            <span>New Research</span>
          </button>
        </div>
      </div>

      <div className="grid grid-cols-1 xl:grid-cols-12 gap-5">
        {/* Left: History */}
        <aside className="xl:col-span-3 glass-panel rounded-xl p-4 space-y-3 max-h-[680px] overflow-y-auto">
          <div className="text-xs font-semibold uppercase tracking-wider text-slate-400">
            Research History ({history.length})
          </div>
          {history.length === 0 ? (
            <div className="text-xs text-slate-500">No investigations yet.</div>
          ) : (
            <div className="space-y-2">
              {history.map((item) => (
                <button
                  key={item.id}
                  type="button"
                  onClick={() => {
                    setSearchParams({ session: item.id });
                    void loadSession(item.id);
                  }}
                  className={`w-full text-left rounded-lg border p-2.5 text-xs transition ${
                    activeSession?.id === item.id
                      ? "border-cyan-500/60 bg-cyan-500/10"
                      : "border-slate-800 bg-slate-950/50 hover:border-slate-700"
                  }`}
                >
                  <div className="font-medium text-slate-100 truncate">{item.title}</div>
                  <div className="text-[11px] text-slate-400 truncate mt-0.5">{item.question}</div>
                  <div className="flex items-center justify-between mt-1.5 text-[10px] text-slate-500">
                    <span>{item.tool_count} tool(s)</span>
                    <span>{item.ai_mode}</span>
                  </div>
                </button>
              ))}
            </div>
          )}
        </aside>

        {/* Center: Conversation & Structured Output */}
        <section className="xl:col-span-5 glass-panel rounded-xl p-5 flex flex-col justify-between min-h-[580px]">
          <div className="space-y-4 overflow-y-auto max-h-[540px] pr-1">
            {!activeSession ? (
              <div className="space-y-4 py-4">
                <div className="text-sm text-slate-300">
                  Ask an astrophysics question or select a benchmark research query:
                </div>
                <div className="grid grid-cols-1 gap-2">
                  {EXAMPLE_QUERIES.map((ex) => (
                    <button
                      key={ex}
                      type="button"
                      onClick={() => void handleRun(ex)}
                      className="text-left rounded-lg border border-slate-800 bg-slate-950/70 hover:border-cyan-500/50 px-3.5 py-2.5 text-xs text-slate-200 transition"
                    >
                      {ex}
                    </button>
                  ))}
                </div>
              </div>
            ) : (
              <div className="space-y-4">
                <div className="flex flex-wrap items-center justify-between gap-2 pb-3 border-b border-slate-800">
                  <div>
                    <h2 className="font-display text-lg font-bold text-white">{activeSession.title}</h2>
                    <div className="text-[11px] text-slate-400">
                      Model: {activeSession.model_name} · Task: {activeSession.task_type}
                    </div>
                  </div>
                  <div className="flex flex-wrap gap-2">
                    <button
                      type="button"
                      disabled={saving}
                      onClick={() => void handleSaveToLibrary()}
                      className="inline-flex items-center gap-1 rounded border border-cyan-500/40 bg-cyan-500/10 px-2.5 py-1 text-[11px] text-cyan-200 hover:bg-cyan-500/20"
                    >
                      <BookmarkPlus className="h-3.5 w-3.5" />
                      <span>{saving ? "Saving..." : "Save"}</span>
                    </button>
                    <button
                      type="button"
                      onClick={() => void downloadResearchReport(activeSession.id, "markdown")}
                      className="inline-flex items-center gap-1 rounded border border-slate-700 bg-slate-900 px-2.5 py-1 text-[11px] text-slate-200 hover:border-cyan-500"
                    >
                      <FileText className="h-3.5 w-3.5" />
                      <span>MD</span>
                    </button>
                    <button
                      type="button"
                      onClick={() => void downloadResearchReport(activeSession.id, "pdf")}
                      className="inline-flex items-center gap-1 rounded border border-slate-700 bg-slate-900 px-2.5 py-1 text-[11px] text-slate-200 hover:border-cyan-500"
                    >
                      <Download className="h-3.5 w-3.5" />
                      <span>PDF</span>
                    </button>
                  </div>
                </div>

                {saveSuccess && (
                  <div className="rounded-lg border border-emerald-500/30 bg-emerald-950/30 px-3 py-2 text-xs text-emerald-200">
                    {saveSuccess}
                  </div>
                )}

                {(activeSession.messages ?? []).map((m) => (
                  <div
                    key={m.id}
                    className={`rounded-xl p-3.5 text-xs leading-relaxed ${
                      m.role === "user"
                        ? "bg-cyan-950/30 border border-cyan-500/30 text-cyan-100 ml-6"
                        : "bg-slate-950/80 border border-slate-800 text-slate-200"
                    }`}
                  >
                    <div className="text-[10px] uppercase tracking-wider text-slate-400 mb-1">
                      {m.role}
                    </div>
                    {m.role === "assistant" ? (
                      <MarkdownBlock content={m.content} />
                    ) : (
                      <div className="whitespace-pre-wrap">{m.content}</div>
                    )}
                  </div>
                ))}
              </div>
            )}
          </div>

          {error && (
            <div className="mt-3 rounded-lg border border-rose-500/40 bg-rose-950/30 px-3 py-2 text-xs text-rose-200">
              {error}
            </div>
          )}

          <form
            onSubmit={(e) => {
              e.preventDefault();
              void handleRun();
            }}
            className="mt-4 pt-3 border-t border-slate-800 flex gap-2"
          >
            <input
              type="text"
              value={question}
              onChange={(e) => setQuestion(e.target.value)}
              placeholder="Ask a physics or astronomy question..."
              aria-label="Research question"
              className="flex-1 rounded-lg bg-slate-950 border border-slate-800 px-3 py-2 text-sm text-white focus:outline-none focus:border-cyan-500"
            />
            <button
              type="submit"
              disabled={running || !question.trim()}
              className="inline-flex items-center gap-1.5 rounded-lg bg-cyan-500 hover:bg-cyan-400 disabled:opacity-40 text-slate-950 font-semibold px-4 py-2 text-sm"
            >
              {running ? <Loader2 className="h-4 w-4 animate-spin" /> : <Send className="h-4 w-4" />}
              <span>{running ? "Running" : "Run"}</span>
            </button>
          </form>
        </section>

        {/* Right: Agent Timeline & Tool Execution Inspector */}
        <aside className="xl:col-span-4 glass-panel rounded-xl p-4 space-y-4 max-h-[680px] overflow-y-auto">
          <div className="text-xs font-semibold uppercase tracking-wider text-slate-400 flex items-center gap-2">
            <Wrench className="h-3.5 w-3.5 text-violet-400" />
            <span>Execution Timeline & Tool Inspector</span>
          </div>

          {running && (
            <div className="rounded-lg border border-cyan-500/30 bg-cyan-950/20 p-3 text-xs text-cyan-200 flex items-center gap-2">
              <Loader2 className="h-4 w-4 animate-spin" />
              <span>Executing LangGraph plan and scientific tools...</span>
            </div>
          )}

          {!activeSession && !running && (
            <div className="text-xs text-slate-500">
              Run a query to inspect the agent&apos;s research plan, selected scientific tools, input
              parameters, retrieved sources, and deterministic calculations.
            </div>
          )}

          {activeSession && (
            <>
              <div className="space-y-1.5">
                <div className="text-[11px] font-semibold text-slate-300">Research Plan</div>
                {activeSession.plan_json.map((step, i) => (
                  <div
                    key={i}
                    className="flex items-start gap-2 text-xs text-slate-300 bg-slate-950/60 border border-slate-800/80 rounded px-2.5 py-1.5"
                  >
                    <CheckCircle2 className="h-3.5 w-3.5 text-emerald-400 shrink-0 mt-0.5" />
                    <span>{step}</span>
                  </div>
                ))}
              </div>

              <div className="space-y-2">
                <div className="text-[11px] font-semibold text-slate-300">
                  Executed Tools ({activeSession.tool_executions.length})
                </div>
                {activeSession.tool_executions.map((tool) => {
                  const open = Boolean(expandedTools[tool.id]);
                  return (
                    <div
                      key={tool.id}
                      className="rounded-lg border border-slate-800 bg-slate-950/70 overflow-hidden"
                    >
                      <button
                        type="button"
                        onClick={() =>
                          setExpandedTools((prev) => ({ ...prev, [tool.id]: !prev[tool.id] }))
                        }
                        className="w-full flex items-center justify-between px-3 py-2 text-xs hover:bg-slate-900/70"
                      >
                        <div className="flex items-center gap-2 font-mono text-cyan-200">
                          {open ? (
                            <ChevronDown className="h-3.5 w-3.5" />
                          ) : (
                            <ChevronRight className="h-3.5 w-3.5" />
                          )}
                          <span>
                            #{tool.step_index} {tool.tool_name}
                          </span>
                        </div>
                        <div className="flex items-center gap-2">
                          <span className="text-[10px] text-slate-500">{tool.duration_ms}ms</span>
                          <StatusBadge status={tool.status} />
                        </div>
                      </button>

                      {open && (
                        <div className="px-3 pb-3 pt-1 border-t border-slate-800 space-y-2 text-[11px]">
                          <div>
                            <div className="text-slate-400 mb-0.5">Inputs:</div>
                            <pre className="bg-slate-900/90 p-2 rounded overflow-x-auto text-slate-200">
                              {JSON.stringify(tool.input_json, null, 2)}
                            </pre>
                          </div>
                          <div>
                            <div className="text-slate-400 mb-0.5">Output Data:</div>
                            <pre className="bg-slate-900/90 p-2 rounded overflow-x-auto max-h-48 text-slate-200">
                              {JSON.stringify(tool.output_json, null, 2)}
                            </pre>
                          </div>
                        </div>
                      )}
                    </div>
                  );
                })}
              </div>

              <div className="space-y-1.5">
                <div className="text-[11px] font-semibold text-slate-300">
                  Sources & Provenance ({activeSession.sources_json.length})
                </div>
                {activeSession.sources_json.map((src, idx) => (
                  <div
                    key={idx}
                    className="rounded bg-slate-950/60 border border-slate-800 px-2.5 py-2 text-[11px] space-y-0.5"
                  >
                    <div className="flex items-center justify-between gap-2">
                      <span className="font-medium text-slate-200">{src.name}</span>
                      {src.status && <StatusBadge status={src.status} />}
                    </div>
                    {src.detail && <div className="text-slate-400">{src.detail}</div>}
                  </div>
                ))}
              </div>
            </>
          )}
        </aside>
      </div>
    </div>
  );
}
