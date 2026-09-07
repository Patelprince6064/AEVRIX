import React, { useState } from 'react';
import { Play, Pause, Square, Trash2, Copy, ChevronRight, Clock, CheckCircle, XCircle, AlertTriangle, Eye } from 'lucide-react';

const STATUS_COLORS = {
  draft: 'bg-gray-600 text-gray-300',
  active: 'bg-green-600/20 text-green-400 border border-green-600/30',
  paused: 'bg-yellow-600/20 text-yellow-400 border border-yellow-600/30',
  running: 'bg-blue-600/20 text-blue-400 border border-blue-600/30',
  completed: 'bg-green-600/20 text-green-400 border border-green-600/30',
  failed: 'bg-red-600/20 text-red-400 border border-red-600/30',
  cancelled: 'bg-gray-600/20 text-gray-400 border border-gray-600/30',
  validating: 'bg-purple-600/20 text-purple-400 border border-purple-600/30',
  ready: 'bg-cyan-600/20 text-cyan-400 border border-cyan-600/30',
  queued: 'bg-orange-600/20 text-orange-400 border border-orange-600/30',
};

const STATUS_ICONS = {
  draft: <Clock size={14} />,
  active: <Play size={14} />,
  paused: <Pause size={14} />,
  running: <Play size={14} className="animate-pulse" />,
  completed: <CheckCircle size={14} />,
  failed: <XCircle size={14} />,
  cancelled: <AlertTriangle size={14} />,
};

export default function WorkflowCard({ workflow, onUpdate, onEdit, onViewExecution }) {
  const [loading, setLoading] = useState(false);
  const [showHistory, setShowHistory] = useState(false);
  const [executions, setExecutions] = useState([]);

  const handleAction = async (action) => {
    setLoading(true);
    try {
      await fetch(`/api/workflows/${workflow.id}/${action}`, { method: 'POST' });
      onUpdate?.();
    } catch (err) {
      console.error(`${action} failed:`, err);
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

  const loadExecutions = async () => {
    try {
      const resp = await fetch(`/api/workflows/${workflow.id}/executions`);
      const data = await resp.json();
      setExecutions(data.executions || []);
      setShowHistory(true);
    } catch (err) {
      console.error('Failed to load executions:', err);
    }
  };

  const steps = workflow.steps || [];
  const stepTypes = [...new Set(steps.map(s => s.step_type || 'agent'))];

  return (
    <div className="bg-gray-800 rounded-lg border border-gray-700 p-4 hover:border-gray-600 transition-colors">
      <div className="flex items-start justify-between mb-3">
        <div className="flex-1 min-w-0">
          <div className="flex items-center gap-2 mb-1">
            <h3 className="text-white font-medium truncate">{workflow.name}</h3>
            <span className={`text-xs px-2 py-0.5 rounded ${STATUS_COLORS[workflow.status] || 'bg-gray-600 text-gray-300'}`}>
              <span className="flex items-center gap-1">
                {STATUS_ICONS[workflow.status]}
                {workflow.status}
              </span>
            </span>
          </div>
          {workflow.description && (
            <p className="text-gray-400 text-sm truncate">{workflow.description}</p>
          )}
        </div>
      </div>

      <div className="flex items-center gap-4 mb-3 text-xs text-gray-400">
        <span>{steps.length} steps</span>
        <span>v{workflow.version || 1}</span>
        {stepTypes.length > 0 && (
          <span className="text-gray-500">{stepTypes.join(' → ')}</span>
        )}
        {workflow.max_retries > 0 && (
          <span>Retry: {workflow.max_retries}x</span>
        )}
      </div>

      {steps.length > 0 && (
        <div className="flex items-center gap-1 mb-3 text-xs">
          {steps.slice(0, 5).map((step, i) => (
            <React.Fragment key={step.step_id}>
              <span className="px-2 py-0.5 bg-gray-700 rounded text-gray-300">{step.step_id}</span>
              {i < Math.min(steps.length, 5) - 1 && <ChevronRight size={12} className="text-gray-500" />}
            </React.Fragment>
          ))}
          {steps.length > 5 && <span className="text-gray-500">+{steps.length - 5} more</span>}
        </div>
      )}

      <div className="flex items-center gap-2 flex-wrap">
        {workflow.status === 'draft' && (
          <button onClick={() => handleAction('activate')} disabled={loading}
            className="px-3 py-1 bg-green-600 hover:bg-green-700 text-white text-xs rounded flex items-center gap-1 disabled:opacity-50">
            <Play size={12} /> Activate
          </button>
        )}
        {workflow.status === 'active' && (
          <>
            <button onClick={() => handleAction('run')} disabled={loading}
              className="px-3 py-1 bg-blue-600 hover:bg-blue-700 text-white text-xs rounded flex items-center gap-1 disabled:opacity-50">
              <Play size={12} /> Run
            </button>
            <button onClick={() => handleAction('pause')} disabled={loading}
              className="px-3 py-1 bg-yellow-600 hover:bg-yellow-700 text-white text-xs rounded flex items-center gap-1 disabled:opacity-50">
              <Pause size={12} /> Pause
            </button>
          </>
        )}
        {workflow.status === 'paused' && (
          <button onClick={() => handleAction('resume')} disabled={loading}
            className="px-3 py-1 bg-green-600 hover:bg-green-700 text-white text-xs rounded flex items-center gap-1 disabled:opacity-50">
            <Play size={12} /> Resume
          </button>
        )}
        {['active', 'running', 'queued'].includes(workflow.status) && (
          <button onClick={() => handleAction('cancel')} disabled={loading}
            className="px-3 py-1 bg-red-600 hover:bg-red-700 text-white text-xs rounded flex items-center gap-1 disabled:opacity-50">
            <Square size={12} /> Cancel
          </button>
        )}
        <button onClick={() => onEdit?.(workflow)} disabled={loading}
          className="px-3 py-1 bg-gray-600 hover:bg-gray-500 text-white text-xs rounded disabled:opacity-50">
          Edit
        </button>
        <button onClick={handleDuplicate} disabled={loading}
          className="px-3 py-1 bg-gray-600 hover:bg-gray-500 text-white text-xs rounded flex items-center gap-1 disabled:opacity-50">
          <Copy size={12} /> Duplicate
        </button>
        <button onClick={loadExecutions} disabled={loading}
          className="px-3 py-1 bg-gray-600 hover:bg-gray-500 text-white text-xs rounded flex items-center gap-1 disabled:opacity-50">
          <Eye size={12} /> History
        </button>
        <button onClick={handleDelete} disabled={loading}
          className="px-3 py-1 bg-red-900/50 hover:bg-red-800 text-red-300 text-xs rounded flex items-center gap-1 disabled:opacity-50 ml-auto">
          <Trash2 size={12} />
        </button>
      </div>

      {showHistory && (
        <div className="mt-3 border-t border-gray-700 pt-3">
          <div className="flex items-center justify-between mb-2">
            <h4 className="text-sm text-gray-300">Execution History</h4>
            <button onClick={() => setShowHistory(false)} className="text-gray-500 hover:text-gray-300 text-xs">Close</button>
          </div>
          {executions.length === 0 ? (
            <p className="text-gray-500 text-xs">No executions yet</p>
          ) : (
            <div className="space-y-1 max-h-40 overflow-y-auto">
              {executions.map(exec => (
                <div key={exec.id}
                  className="flex items-center gap-2 text-xs p-1.5 bg-gray-700/50 rounded cursor-pointer hover:bg-gray-700"
                  onClick={() => onViewExecution?.(exec)}>
                  <span className={`w-2 h-2 rounded-full ${
                    exec.status === 'completed' ? 'bg-green-400' :
                    exec.status === 'failed' ? 'bg-red-400' :
                    exec.status === 'running' ? 'bg-blue-400' : 'bg-gray-400'
                  }`} />
                  <span className="text-gray-300">{exec.id.slice(0, 8)}</span>
                  <span className="text-gray-500">{exec.status}</span>
                  <span className="text-gray-500 ml-auto">{exec.trigger_type}</span>
                </div>
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  );
}
