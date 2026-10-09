import React, { useState, useEffect, useCallback, useRef } from 'react';
import { browserApi } from '../../services/browserApi';

const STATUS_STYLES = {
  queued: 'bg-gray-500/20 text-gray-400',
  running: 'bg-blue-500/20 text-blue-400',
  awaiting_approval: 'bg-amber-500/20 text-amber-400',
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

export function BrowserUseTaskPanel() {
  const [taskInput, setTaskInput] = useState('');
  const [urlInput, setUrlInput] = useState('');
  const [activeTask, setActiveTask] = useState(null);
  const [history, setHistory] = useState([]);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState(null);
  const pollRef = useRef(null);

  const loadHistory = useCallback(async () => {
    try {
      const data = await browserApi.listUseTasks(10);
      setHistory(Array.isArray(data) ? data : []);
    } catch (e) {
      console.error('Failed to load browser tasks:', e);
    }
  }, []);

  useEffect(() => {
    loadHistory();
    return () => { if (pollRef.current) clearInterval(pollRef.current); };
  }, [loadHistory]);

  const pollTask = useCallback(async (taskId) => {
    try {
      const updated = await browserApi.getUseTask(taskId);
      setActiveTask(updated);
      if (['completed', 'failed', 'cancelled'].includes(updated.status)) {
        if (pollRef.current) clearInterval(pollRef.current);
        loadHistory();
      }
    } catch (e) {
      console.error('Failed to poll task:', e);
    }
  }, [loadHistory]);

  const submitTask = async (e) => {
    e.preventDefault();
    if (!taskInput.trim() || submitting) return;
    setSubmitting(true);
    setError(null);
    try {
      let startUrl = urlInput.trim() || null;
      if (startUrl && !startUrl.startsWith('http://') && !startUrl.startsWith('https://')) {
        startUrl = 'https://' + startUrl;
      }
      const created = await browserApi.createUseTask(taskInput.trim(), startUrl, 10);
      setActiveTask(created);
      setTaskInput('');
      if (pollRef.current) clearInterval(pollRef.current);
      pollRef.current = setInterval(() => pollTask(created.task_id), 3000);
    } catch (err) {
      setError(err.message);
    } finally {
      setSubmitting(false);
    }
  };

  const cancelTask = async () => {
    if (!activeTask) return;
    try {
      const updated = await browserApi.cancelUseTask(activeTask.task_id);
      setActiveTask(updated);
      if (pollRef.current) clearInterval(pollRef.current);
      loadHistory();
    } catch (e) {
      setError(e.message);
    }
  };

  const decide = async (decision) => {
    if (!activeTask) return;
    try {
      const updated = await browserApi.decideUseTask(activeTask.task_id, decision);
      setActiveTask(updated);
      loadHistory();
    } catch (e) {
      setError(e.message);
    }
  };

  const isRunning = activeTask && ['queued', 'running'].includes(activeTask.status);

  return (
    <div className="border-b border-white/[0.08] bg-white/[0.015] px-6 py-4">
      <div className="flex items-center gap-2 mb-3">
        <span className="text-[10px] font-mono uppercase tracking-[0.15em] text-gray-500">Autonomous Task</span>
        <span className="text-[10px] font-mono text-gray-600">browser-use · read-only research</span>
        {activeTask && <StatusBadge status={activeTask.status} />}
      </div>

      {/* Task input */}
      <form onSubmit={submitTask} className="flex flex-col gap-2">
        <textarea
          value={taskInput}
          onChange={(e) => setTaskInput(e.target.value)}
          placeholder="e.g. Open the official Python website, find the current stable version, and summarize with source URL"
          rows={2}
          disabled={isRunning || submitting}
          className="w-full px-3 py-2 text-xs bg-black/40 border border-white/[0.08] text-white placeholder:text-gray-600 focus:outline-none focus:border-white/20 resize-y disabled:opacity-50"
        />
        <div className="flex items-center gap-2">
          <input
            type="text"
            value={urlInput}
            onChange={(e) => setUrlInput(e.target.value)}
            placeholder="Optional start URL"
            disabled={isRunning || submitting}
            className="flex-1 px-3 py-1.5 text-xs bg-black/40 border border-white/[0.08] text-white placeholder:text-gray-600 focus:outline-none focus:border-white/20 font-mono disabled:opacity-50"
          />
          <button
            type="submit"
            disabled={isRunning || submitting || !taskInput.trim()}
            className="px-4 py-1.5 text-xs font-medium bg-blue-600 hover:bg-blue-500 text-white transition-colors disabled:opacity-50"
          >
            {submitting ? 'Starting…' : isRunning ? 'Running…' : 'Run Task'}
          </button>
          {isRunning && (
            <button
              type="button"
              onClick={cancelTask}
              className="px-3 py-1.5 text-xs bg-white/[0.06] hover:bg-white/[0.1] border border-white/[0.12] transition-colors"
            >
              Cancel
            </button>
          )}
        </div>
      </form>

      {error && (
        <div className="mt-2 px-3 py-2 text-xs bg-red-500/10 border border-red-500/30 text-red-300">
          {error}
        </div>
      )}

      {/* Approval checkpoint */}
      {activeTask?.status === 'awaiting_approval' && (
        <div className="mt-3 px-3 py-2 bg-amber-500/5 border border-amber-500/20">
          <p className="text-xs text-amber-300 mb-1">Approval required — agent stopped before a consequential action</p>
          <p className="text-[11px] text-gray-400 mb-2">{activeTask.approval_reason}</p>
          <p className="text-[11px] text-gray-500 mb-2">Approving only acknowledges review. The action is never executed automatically.</p>
          <div className="flex gap-2">
            <button onClick={() => decide('approve')} className="px-3 py-1 text-xs bg-emerald-600 hover:bg-emerald-500 text-white">Approve</button>
            <button onClick={() => decide('reject')} className="px-3 py-1 text-xs bg-white/[0.06] hover:bg-white/[0.1] border border-white/[0.12]">Reject</button>
          </div>
        </div>
      )}

      {/* Result */}
      {activeTask && ['completed', 'failed'].includes(activeTask.status) && (
        <div className="mt-3 text-xs">
          {activeTask.final_url && (
            <p className="font-mono text-[11px] text-blue-400 break-all mb-1">{activeTask.final_url}</p>
          )}
          {activeTask.summary && (
            <p className="text-gray-300 leading-relaxed whitespace-pre-wrap mb-2">{activeTask.summary}</p>
          )}
          {activeTask.error && (
            <p className="text-red-300 mb-2">{activeTask.error}</p>
          )}
          {activeTask.sources?.length > 0 && (
            <div className="mb-2">
              <p className="text-[10px] font-mono uppercase tracking-wider text-gray-500 mb-1">Sources</p>
              <ul className="space-y-0.5">
                {activeTask.sources.map((src) => (
                  <li key={src}>
                    <a href={src} target="_blank" rel="noreferrer" className="font-mono text-[11px] text-blue-400 hover:underline break-all">{src}</a>
                  </li>
                ))}
              </ul>
            </div>
          )}
          {activeTask.steps?.length > 0 && (
            <details className="mt-1">
              <summary className="text-[11px] text-gray-500 cursor-pointer hover:text-gray-300">
                {activeTask.steps.length} steps
              </summary>
              <ol className="mt-1 space-y-0.5 font-mono text-[11px] text-gray-400">
                {activeTask.steps.map((s, i) => (
                  <li key={i}><span className="text-gray-600">{s.step}.</span> {s.action}</li>
                ))}
              </ol>
            </details>
          )}
        </div>
      )}

      {/* Recent history */}
      {history.length > 0 && (
        <div className="mt-3">
          <p className="text-[10px] font-mono uppercase tracking-wider text-gray-600 mb-1">Recent tasks</p>
          <ul className="space-y-1">
            {history.slice(0, 5).map((t) => (
              <li key={t.task_id}>
                <button
                  onClick={() => setActiveTask(t)}
                  className="w-full text-left flex items-center gap-2 text-[11px] text-gray-400 hover:text-gray-200 truncate"
                >
                  <StatusBadge status={t.status} />
                  <span className="truncate">{t.summary || t.task_id.slice(0, 8)}</span>
                </button>
              </li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );
}
