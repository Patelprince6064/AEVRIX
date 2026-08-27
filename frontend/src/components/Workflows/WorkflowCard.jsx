import React, { useState } from 'react';
import { Play, Pause, Trash2, Copy, Clock, CheckCircle, XCircle, AlertTriangle } from 'lucide-react';

const STATUS_COLORS = {
  draft: 'bg-gray-600',
  active: 'bg-green-600',
  paused: 'bg-yellow-600',
  running: 'bg-blue-600',
  failed: 'bg-red-600',
  completed: 'bg-green-700',
  cancelled: 'bg-gray-500',
};

const STATUS_ICONS = {
  draft: Clock,
  active: Play,
  paused: Pause,
  running: AlertTriangle,
  failed: XCircle,
  completed: CheckCircle,
  cancelled: XCircle,
};

export default function WorkflowCard({ workflow, onUpdate }) {
  const [loading, setLoading] = useState(false);
  const status = workflow.status || 'draft';
  const StatusIcon = STATUS_ICONS[status] || Clock;

  const handleAction = async (action) => {
    setLoading(true);
    try {
      await fetch(`/api/workflows/${workflow.id}/${action}`, { method: 'POST' });
      onUpdate?.();
    } catch (err) {
      console.error(`Action ${action} failed:`, err);
    } finally {
      setLoading(false);
    }
  };

  const handleDelete = async () => {
    if (!confirm('Delete this workflow?')) return;
    setLoading(true);
    try {
      await fetch(`/api/workflows/${workflow.id}`, { method: 'DELETE' });
      onUpdate?.();
    } catch (err) {
      console.error('Delete failed:', err);
    } finally {
      setLoading(false);
    }
  };

  const handleDuplicate = async () => {
    setLoading(true);
    try {
      await fetch(`/api/workflows/${workflow.id}/duplicate`, { method: 'POST' });
      onUpdate?.();
    } catch (err) {
      console.error('Duplicate failed:', err);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="bg-gray-800 rounded-lg p-4 border border-gray-700">
      <div className="flex items-start justify-between">
        <div className="flex-1">
          <div className="flex items-center gap-3 mb-2">
            <StatusIcon size={16} className={`text-${status === 'active' ? 'green' : status === 'failed' ? 'red' : status === 'paused' ? 'yellow' : 'gray'}-400`} />
            <h3 className="text-white font-medium">{workflow.name}</h3>
            <span className={`px-2 py-0.5 rounded text-xs text-white ${STATUS_COLORS[status]}`}>
              {status}
            </span>
          </div>
          {workflow.description && (
            <p className="text-gray-400 text-sm mb-2">{workflow.description}</p>
          )}
          <div className="flex gap-4 text-xs text-gray-500">
            {workflow.next_run_at && <span>Next: {new Date(workflow.next_run_at).toLocaleString()}</span>}
            {workflow.last_run_at && <span>Last: {new Date(workflow.last_run_at).toLocaleString()}</span>}
            {workflow.steps?.length > 0 && <span>{workflow.steps.length} steps</span>}
          </div>
        </div>
      </div>

      <div className="flex gap-2 mt-3 pt-3 border-t border-gray-700">
        {status === 'draft' && (
          <button onClick={() => handleAction('activate')} disabled={loading}
            className="px-3 py-1 bg-green-600 hover:bg-green-700 text-white text-xs rounded disabled:opacity-50">
            Activate
          </button>
        )}
        {status === 'active' && (
          <button onClick={() => handleAction('pause')} disabled={loading}
            className="px-3 py-1 bg-yellow-600 hover:bg-yellow-700 text-white text-xs rounded disabled:opacity-50">
            Pause
          </button>
        )}
        {status === 'paused' && (
          <button onClick={() => handleAction('resume')} disabled={loading}
            className="px-3 py-1 bg-blue-600 hover:bg-blue-700 text-white text-xs rounded disabled:opacity-50">
            Resume
          </button>
        )}
        {(status === 'active' || status === 'running') && (
          <button onClick={() => handleAction('cancel')} disabled={loading}
            className="px-3 py-1 bg-red-600 hover:bg-red-700 text-white text-xs rounded disabled:opacity-50">
            Cancel
          </button>
        )}
        <button onClick={() => handleAction('run')} disabled={loading || status === 'running'}
          className="px-3 py-1 bg-purple-600 hover:bg-purple-700 text-white text-xs rounded disabled:opacity-50">
          Run Now
        </button>
        <button onClick={handleDuplicate} disabled={loading}
          className="px-3 py-1 bg-gray-600 hover:bg-gray-700 text-white text-xs rounded disabled:opacity-50">
          <Copy size={12} />
        </button>
        <button onClick={handleDelete} disabled={loading}
          className="px-3 py-1 bg-red-800 hover:bg-red-900 text-white text-xs rounded disabled:opacity-50">
          <Trash2 size={12} />
        </button>
      </div>
    </div>
  );
}
