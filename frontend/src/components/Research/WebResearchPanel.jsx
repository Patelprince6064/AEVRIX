import React, { useState, useEffect, useCallback, useRef } from 'react';
import { researchApi } from '../../services/researchApi';

const STATUS_STYLES = {
  queued: 'bg-gray-500/20 text-gray-400',
  running: 'bg-blue-500/20 text-blue-400',
  completed: 'bg-emerald-500/20 text-emerald-400',
  failed: 'bg-red-500/20 text-red-400',
  cancelled: 'bg-gray-500/20 text-gray-500',
};

function StatusBadge({ status }) {
  return (
    <span className={`px-2 py-0.5 text-[10px] font-bold uppercase tracking-wider rounded ${STATUS_STYLES[status] || STATUS_STYLES.queued}`}>
      {status?.replace('_', ' ')}
    </span>
  );
}

export function WebResearchPanel() {
  const [queryInput, setQueryInput] = useState('');
  const [urlsInput, setUrlsInput] = useState('');
  const [mode, setMode] = useState('crawl');
  const [maxPages, setMaxPages] = useState(5);
  const [maxDepth, setMaxDepth] = useState(2);
  const [ingestRag, setIngestRag] = useState(false);
  const [activeTask, setActiveTask] = useState(null);
  const [history, setHistory] = useState([]);
  const [submitting, setSubmitting] = useState(false);
  const [ingesting, setIngesting] = useState(false);
  const [error, setError] = useState(null);
  const [expandedPage, setExpandedPage] = useState(null);
  const pollRef = useRef(null);

  const loadHistory = useCallback(async () => {
    try {
      const data = await researchApi.listTasks(10);
      setHistory(Array.isArray(data) ? data : []);
    } catch (e) {
      console.error('Failed to load research tasks:', e);
    }
  }, []);

  useEffect(() => {
    loadHistory();
    return () => {
      if (pollRef.current) clearInterval(pollRef.current);
    };
  }, [loadHistory]);

  const pollTask = useCallback(async (taskId) => {
    try {
      const updated = await researchApi.getTask(taskId);
      setActiveTask(updated);
      if (['completed', 'failed', 'cancelled'].includes(updated.status)) {
        if (pollRef.current) clearInterval(pollRef.current);
        loadHistory();
      }
    } catch (e) {
      console.error('Failed to poll research task:', e);
    }
  }, [loadHistory]);

  const submitResearch = async (e) => {
    e.preventDefault();
    if (!queryInput.trim() || submitting) return;

    const urls = urlsInput
      .split(/[\n,]+/)
      .map((u) => u.trim())
      .filter((u) => u.length > 0);

    if (urls.length === 0) {
      setError('Please provide at least one valid starting URL (http/https).');
      return;
    }

    setSubmitting(true);
    setError(null);

    try {
      const formattedUrls = urls.map((u) =>
        u.startsWith('http://') || u.startsWith('https://') ? u : `https://${u}`
      );

      const created = await researchApi.createTask({
        query: queryInput.trim(),
        startUrls: formattedUrls,
        mode,
        maxPages: Number(maxPages),
        maxDepth: Number(maxDepth),
        ingestIntoRag: ingestRag,
      });

      setActiveTask(created);
      setQueryInput('');
      setUrlsInput('');
      if (pollRef.current) clearInterval(pollRef.current);
      pollRef.current = setInterval(() => pollTask(created.task_id), 2500);
    } catch (err) {
      setError(err.message || 'Failed to start research task');
    } finally {
      setSubmitting(false);
    }
  };

  const cancelTask = async () => {
    if (!activeTask) return;
    try {
      const updated = await researchApi.cancelTask(activeTask.task_id);
      setActiveTask(updated);
      if (pollRef.current) clearInterval(pollRef.current);
      loadHistory();
    } catch (e) {
      setError(e.message);
    }
  };

  const triggerIngest = async () => {
    if (!activeTask) return;
    setIngesting(true);
    try {
      const updated = await researchApi.ingestTask(activeTask.task_id);
      setActiveTask(updated);
      loadHistory();
    } catch (e) {
      setError(e.message);
    } finally {
      setIngesting(false);
    }
  };

  return (
    <div className="flex flex-col h-full bg-[#0a0a0a] text-gray-200 overflow-y-auto p-4 gap-4">
      {/* Top Header */}
      <div className="flex items-center justify-between border-b border-white/[0.08] pb-3">
        <div>
          <h2 className="text-sm font-semibold tracking-wide text-white flex items-center gap-2">
            <span className="w-2 h-2 rounded-full bg-emerald-500"></span>
            CRAWL4AI WEB RESEARCH & RAG INGESTION
          </h2>
          <p className="text-xs text-gray-400 mt-0.5">
            Bounded multi-page crawling, structured Markdown extraction, and semantic vector knowledge indexing.
          </p>
        </div>
      </div>

      {/* Submission Form */}
      <form onSubmit={submitResearch} className="bg-white/[0.02] border border-white/[0.08] rounded-xl p-4 flex flex-col gap-3">
        <div>
          <label className="block text-xs font-medium text-gray-300 mb-1">Research Question or Topic</label>
          <input
            type="text"
            value={queryInput}
            onChange={(e) => setQueryInput(e.target.value)}
            placeholder="e.g. FastAPI dependency injection patterns and testing recommendations"
            disabled={submitting}
            className="w-full bg-black/40 border border-white/[0.1] rounded-lg px-3 py-2 text-xs text-white placeholder-gray-500 focus:outline-none focus:border-emerald-500"
          />
        </div>

        <div>
          <label className="block text-xs font-medium text-gray-300 mb-1">
            Starting URLs <span className="text-gray-500">(comma or newline separated)</span>
          </label>
          <textarea
            rows={2}
            value={urlsInput}
            onChange={(e) => setUrlsInput(e.target.value)}
            placeholder="https://fastapi.tiangolo.com/tutorial/dependencies/"
            disabled={submitting}
            className="w-full bg-black/40 border border-white/[0.1] rounded-lg px-3 py-2 text-xs text-white placeholder-gray-500 focus:outline-none focus:border-emerald-500 font-mono"
          />
        </div>

        {/* Controls row */}
        <div className="grid grid-cols-2 md:grid-cols-4 gap-3 pt-1">
          <div>
            <label className="block text-[11px] text-gray-400 mb-1">Mode</label>
            <select
              value={mode}
              onChange={(e) => setMode(e.target.value)}
              className="w-full bg-black/40 border border-white/[0.1] rounded-lg px-2 py-1.5 text-xs text-white focus:outline-none focus:border-emerald-500"
            >
              <option value="crawl">Bounded Crawl</option>
              <option value="research">Evidence Synthesis</option>
              <option value="single">Single Page</option>
              <option value="structured">Structured Extract</option>
            </select>
          </div>

          <div>
            <label className="block text-[11px] text-gray-400 mb-1">Max Pages (1-15)</label>
            <input
              type="number"
              min={1}
              max={15}
              value={maxPages}
              onChange={(e) => setMaxPages(e.target.value)}
              className="w-full bg-black/40 border border-white/[0.1] rounded-lg px-2 py-1.5 text-xs text-white focus:outline-none focus:border-emerald-500"
            />
          </div>

          <div>
            <label className="block text-[11px] text-gray-400 mb-1">Max Depth (1-3)</label>
            <input
              type="number"
              min={1}
              max={3}
              value={maxDepth}
              onChange={(e) => setMaxDepth(e.target.value)}
              className="w-full bg-black/40 border border-white/[0.1] rounded-lg px-2 py-1.5 text-xs text-white focus:outline-none focus:border-emerald-500"
            />
          </div>

          <div className="flex flex-col justify-end">
            <label className="flex items-center gap-2 cursor-pointer pb-1.5">
              <input
                type="checkbox"
                checked={ingestRag}
                onChange={(e) => setIngestRag(e.target.checked)}
                className="rounded bg-black/40 border-white/[0.2] text-emerald-500 focus:ring-0"
              />
              <span className="text-xs text-gray-300 font-medium">Ingest to RAG</span>
            </label>
          </div>
        </div>

        <div className="flex justify-end pt-2">
          <button
            type="submit"
            disabled={submitting || !queryInput.trim()}
            className="px-4 py-2 bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-medium rounded-lg transition-colors disabled:opacity-50 flex items-center gap-2"
          >
            {submitting ? (
              <>
                <span className="w-3 h-3 border-2 border-white/20 border-t-white rounded-full animate-spin"></span>
                Starting Crawl...
              </>
            ) : (
              'Start Research'
            )}
          </button>
        </div>
      </form>

      {error && (
        <div className="bg-red-500/10 border border-red-500/30 text-red-400 px-3 py-2 rounded-lg text-xs flex justify-between items-center">
          <span>{error}</span>
          <button onClick={() => setError(null)} className="underline ml-2">Dismiss</button>
        </div>
      )}

      {/* Active Task View */}
      {activeTask && (
        <div className="bg-white/[0.02] border border-white/[0.08] rounded-xl p-4 flex flex-col gap-3">
          <div className="flex items-center justify-between border-b border-white/[0.06] pb-3">
            <div className="flex items-center gap-2">
              <StatusBadge status={activeTask.status} />
              <span className="text-xs font-medium text-white">{activeTask.query}</span>
            </div>
            <div className="flex items-center gap-2">
              {['queued', 'running'].includes(activeTask.status) && (
                <button
                  onClick={cancelTask}
                  className="px-2.5 py-1 bg-red-600/20 hover:bg-red-600/30 text-red-300 text-xs rounded border border-red-500/30"
                >
                  Cancel
                </button>
              )}
              {activeTask.status === 'completed' && !activeTask.ingested && (
                <button
                  onClick={triggerIngest}
                  disabled={ingesting}
                  className="px-2.5 py-1 bg-emerald-600/20 hover:bg-emerald-600/30 text-emerald-300 text-xs rounded border border-emerald-500/30"
                >
                  {ingesting ? 'Ingesting...' : 'Ingest into RAG'}
                </button>
              )}
              {activeTask.ingested && (
                <span className="px-2 py-0.5 bg-emerald-500/20 text-emerald-400 text-[10px] font-bold rounded">
                  ✓ Ingested in RAG
                </span>
              )}
            </div>
          </div>

          {/* Research Summary */}
          {activeTask.summary && (
            <div className="bg-black/30 border border-white/[0.05] rounded-lg p-3">
              <h3 className="text-xs font-semibold text-gray-300 mb-1.5">Research Summary & Findings:</h3>
              <div className="text-xs text-gray-300 whitespace-pre-wrap leading-relaxed">
                {activeTask.summary}
              </div>
            </div>
          )}

          {/* Evidence Citations */}
          {activeTask.evidence && activeTask.evidence.length > 0 && (
            <div className="flex flex-col gap-2">
              <h3 className="text-xs font-semibold text-gray-300">Grounded Evidence Excerpts:</h3>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-2">
                {activeTask.evidence.map((ev, idx) => (
                  <div key={idx} className="bg-white/[0.02] border border-white/[0.06] rounded p-2.5 text-xs flex flex-col gap-1">
                    <p className="text-gray-200 font-medium">{ev.claim}</p>
                    <p className="text-[11px] text-gray-400 italic">"{ev.evidence_excerpt}"</p>
                    <a
                      href={ev.source_url}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="text-[11px] text-emerald-400 hover:underline truncate mt-1"
                    >
                      Source: {ev.page_title || ev.source_url}
                    </a>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Crawled Pages Details */}
          {activeTask.pages && activeTask.pages.length > 0 && (
            <div className="flex flex-col gap-2 pt-2 border-t border-white/[0.06]">
              <h3 className="text-xs font-semibold text-gray-300">
                Crawled Pages ({activeTask.pages.length}):
              </h3>
              <div className="flex flex-col gap-2">
                {activeTask.pages.map((p, idx) => (
                  <div key={idx} className="bg-black/40 border border-white/[0.06] rounded-lg p-2.5 text-xs">
                    <div className="flex items-center justify-between">
                      <div className="flex items-center gap-2 truncate">
                        <span className={`w-2 h-2 rounded-full ${p.success ? 'bg-emerald-400' : 'bg-red-400'}`}></span>
                        <a
                          href={p.canonical_url || p.url}
                          target="_blank"
                          rel="noopener noreferrer"
                          className="font-medium text-white hover:text-emerald-400 truncate"
                        >
                          {p.title || p.url}
                        </a>
                      </div>
                      <button
                        onClick={() => setExpandedPage(expandedPage === idx ? null : idx)}
                        className="text-[11px] text-gray-400 hover:text-white underline ml-2"
                      >
                        {expandedPage === idx ? 'Hide Content' : 'Preview Content'}
                      </button>
                    </div>

                    {expandedPage === idx && (
                      <div className="mt-2.5 pt-2 border-t border-white/[0.05] bg-black/60 rounded p-2 max-h-60 overflow-y-auto font-mono text-[11px] text-gray-300 whitespace-pre-wrap">
                        {p.markdown || '(No markdown content extracted)'}
                      </div>
                    )}
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      )}

      {/* History */}
      {history.length > 0 && (
        <div className="bg-white/[0.02] border border-white/[0.08] rounded-xl p-4 flex flex-col gap-2 mt-2">
          <h3 className="text-xs font-semibold text-gray-300 mb-1">Recent Research Tasks</h3>
          <div className="divide-y divide-white/[0.05]">
            {history.map((t) => (
              <div
                key={t.task_id}
                onClick={() => setActiveTask(t)}
                className="py-2 flex items-center justify-between hover:bg-white/[0.02] px-2 rounded cursor-pointer transition-colors"
              >
                <div className="flex items-center gap-2 truncate">
                  <StatusBadge status={t.status} />
                  <span className="text-xs text-white truncate">{t.query}</span>
                </div>
                <div className="flex items-center gap-2 text-[11px] text-gray-500">
                  <span>{t.pages_count} pages</span>
                  {t.ingested && <span className="text-emerald-400">RAG</span>}
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
