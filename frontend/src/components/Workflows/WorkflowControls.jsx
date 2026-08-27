import React, { useState } from 'react';
import { Play, Pause, StopCircle, RotateCcw, Loader2 } from 'lucide-react';

const ACTION_MAP = {
  active:   { label: 'Pause',   action: 'pause',   icon: Pause,      color: 'bg-yellow-600 hover:bg-yellow-700' },
  paused:   { label: 'Resume',  action: 'resume',  icon: Play,       color: 'bg-blue-600 hover:bg-blue-700' },
  draft:    { label: 'Activate', action: 'activate', icon: Play,     color: 'bg-green-600 hover:bg-green-700' },
  running:  { label: 'Cancel',  action: 'cancel',  icon: StopCircle, color: 'bg-red-600 hover:bg-red-700' },
  failed:   { label: 'Retry',   action: 'run',     icon: RotateCcw,  color: 'bg-purple-600 hover:bg-purple-700' },
  completed:{ label: 'Run Again', action: 'run',   icon: Play,       color: 'bg-purple-600 hover:bg-purple-700' },
};

export default function WorkflowControls({ workflow, onUpdate }) {
  const [loading, setLoading] = useState(null);
  const status = workflow?.status || 'draft';
  const primary = ACTION_MAP[status];

  const execute = async (action) => {
    setLoading(action);
    try {
      await fetch(`/api/workflows/${workflow.id}/${action}`, { method: 'POST' });
      onUpdate?.();
    } catch (err) {
      console.error(`Action ${action} failed:`, err);
    } finally {
      setLoading(null);
    }
  };

  const handleDelete = async () => {
    if (!confirm('Permanently delete this workflow?')) return;
    setLoading('delete');
    try {
      await fetch(`/api/workflows/${workflow.id}`, { method: 'DELETE' });
      onUpdate?.();
    } catch (err) {
      console.error('Delete failed:', err);
    } finally {
      setLoading(null);
    }
  };

  if (!workflow) return null;

  return (
    <div className="flex items-center gap-2">
      {primary && (
        <button
          onClick={() => execute(primary.action)}
          disabled={loading !== null}
          className={`flex items-center gap-1.5 px-3 py-1.5 text-white text-sm rounded disabled:opacity-50 ${primary.color}`}
        >
          {loading === primary.action ? (
            <Loader2 size={14} className="animate-spin" />
          ) : (
            <primary.icon size={14} />
          )}
          {primary.label}
        </button>
      )}

      {(status === 'active' || status === 'running') && (
        <button
          onClick={() => execute('cancel')}
          disabled={loading !== null}
          className="flex items-center gap-1.5 px-3 py-1.5 bg-red-600 hover:bg-red-700 text-white text-sm rounded disabled:opacity-50"
        >
          {loading === 'cancel' ? <Loader2 size={14} className="animate-spin" /> : <StopCircle size={14} />}
          Cancel
        </button>
      )}

      {status !== 'running' && status !== 'active' && (
        <button
          onClick={() => execute('run')}
          disabled={loading !== null}
          className="flex items-center gap-1.5 px-3 py-1.5 bg-purple-600 hover:bg-purple-700 text-white text-sm rounded disabled:opacity-50"
        >
          {loading === 'run' ? <Loader2 size={14} className="animate-spin" /> : <Play size={14} />}
          Run Now
        </button>
      )}

      <button
        onClick={handleDelete}
        disabled={loading !== null}
        className="flex items-center gap-1.5 px-3 py-1.5 bg-red-800 hover:bg-red-900 text-white text-sm rounded disabled:opacity-50"
      >
        {loading === 'delete' ? <Loader2 size={14} className="animate-spin" /> : <StopCircle size={14} />}
        Delete
      </button>
    </div>
  );
}
