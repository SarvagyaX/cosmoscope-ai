import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { BookMarked, Download, ExternalLink, FileText, Trash2 } from "lucide-react";
import { apiRequest, downloadResearchReport } from "../api/client";
import { MarkdownBlock } from "../components/MarkdownBlock";
import { useAuth } from "../context/AuthContext";
import type { SavedResearchItem } from "../types/api";

export function ResearchLibraryPage() {
  const { user } = useAuth();
  const [items, setItems] = useState<SavedResearchItem[]>([]);
  const [filter, setFilter] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadSaved = useCallback(async () => {
    if (!user) return;
    setLoading(true);
    setError(null);
    try {
      const data = await apiRequest<SavedResearchItem[]>("/api/research/saved");
      setItems(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load saved research.");
    } finally {
      setLoading(false);
    }
  }, [user]);

  useEffect(() => {
    void loadSaved();
  }, [loadSaved]);

  const handleDelete = async (id: string) => {
    try {
      await apiRequest(`/api/research/saved/${encodeURIComponent(id)}`, { method: "DELETE" });
      setItems((prev) => prev.filter((i) => i.id !== id));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Delete failed.");
    }
  };

  if (!user) {
    return (
      <div className="glass-panel rounded-2xl p-8 max-w-xl mx-auto text-center space-y-4 my-10">
        <BookMarked className="h-10 w-10 text-violet-400 mx-auto" />
        <h1 className="font-display text-2xl font-bold text-white">Research Library</h1>
        <p className="text-sm text-slate-300">
          Sign in to access your saved astrophysics investigations and downloadable reports.
        </p>
        <Link
          to="/settings"
          className="inline-block rounded-lg bg-cyan-500 hover:bg-cyan-400 text-slate-950 font-semibold px-5 py-2 text-sm"
        >
          Go to Settings / Sign In
        </Link>
      </div>
    );
  }

  const visible = items.filter((item) => {
    const q = filter.toLowerCase().trim();
    if (!q) return true;
    return (
      item.title.toLowerCase().includes(q) ||
      item.notes.toLowerCase().includes(q) ||
      item.tags_json.some((t) => t.toLowerCase().includes(q))
    );
  });

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="font-display text-2xl sm:text-3xl font-bold text-white flex items-center gap-2.5">
            <BookMarked className="h-7 w-7 text-violet-400" />
            <span>Research Library</span>
          </h1>
          <p className="text-sm text-slate-400">
            Saved investigations with full provenance, Markdown, and PDF report exports.
          </p>
        </div>
        <input
          type="text"
          value={filter}
          onChange={(e) => setFilter(e.target.value)}
          placeholder="Filter saved reports..."
          className="rounded-lg bg-slate-950 border border-slate-800 px-3 py-2 text-sm text-white w-full sm:w-64"
        />
      </div>

      {error && (
        <div className="rounded-lg border border-rose-500/40 bg-rose-950/30 p-3 text-sm text-rose-200">
          {error}
        </div>
      )}

      {loading ? (
        <div className="text-sm text-slate-400">Loading saved investigations...</div>
      ) : visible.length === 0 ? (
        <div className="glass-panel rounded-xl p-8 text-center text-sm text-slate-400">
          No saved investigations found. Run a query in the AI Research Workspace and click Save.
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {visible.map((item) => (
            <div key={item.id} className="glass-panel rounded-xl p-5 space-y-3">
              <div className="flex items-start justify-between gap-3">
                <div>
                  <h2 className="font-display text-lg font-semibold text-white">{item.title}</h2>
                  <div className="text-[11px] text-slate-500">
                    Saved {new Date(item.created_at).toLocaleString()}
                  </div>
                </div>
                <button
                  type="button"
                  onClick={() => void handleDelete(item.id)}
                  title="Remove from library"
                  className="p-1.5 rounded border border-slate-800 text-slate-400 hover:text-rose-300 hover:border-rose-500/40"
                >
                  <Trash2 className="h-4 w-4" />
                </button>
              </div>

              <div className="text-xs text-slate-300 line-clamp-3">
                <MarkdownBlock content={item.notes || "No notes."} />
              </div>

              <div className="flex flex-wrap gap-1.5">
                {item.tags_json.map((tag) => (
                  <span
                    key={tag}
                    className="rounded-full bg-slate-900 border border-slate-700 px-2 py-0.5 text-[10px] text-slate-300"
                  >
                    {tag}
                  </span>
                ))}
              </div>

              <div className="flex flex-wrap gap-2 pt-2 border-t border-slate-800">
                <Link
                  to={`/research?session=${item.session_id}`}
                  className="inline-flex items-center gap-1 rounded border border-cyan-500/40 bg-cyan-500/10 px-2.5 py-1 text-xs text-cyan-200 hover:bg-cyan-500/20"
                >
                  <ExternalLink className="h-3.5 w-3.5" />
                  <span>Open Session</span>
                </Link>
                <button
                  type="button"
                  onClick={() => void downloadResearchReport(item.session_id, "markdown")}
                  className="inline-flex items-center gap-1 rounded border border-slate-700 bg-slate-900 px-2.5 py-1 text-xs text-slate-200 hover:border-cyan-500"
                >
                  <FileText className="h-3.5 w-3.5" />
                  <span>Markdown</span>
                </button>
                <button
                  type="button"
                  onClick={() => void downloadResearchReport(item.session_id, "pdf")}
                  className="inline-flex items-center gap-1 rounded border border-slate-700 bg-slate-900 px-2.5 py-1 text-xs text-slate-200 hover:border-cyan-500"
                >
                  <Download className="h-3.5 w-3.5" />
                  <span>PDF</span>
                </button>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
