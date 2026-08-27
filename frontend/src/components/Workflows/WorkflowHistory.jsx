import React, { useState, useEffect } from 'react';
import { ArrowLeft, Clock, CheckCircle, XCircle, AlertTriangle, Loader2, RefreshCw } from 'lucide-react';
import ExecutionDetails from './ExecutionDetails';

const STATUS_STYLES = {
  completed: { icon: CheckCircle, color: 'text-green-400', bg: 'bg-green-900/30' },
  running:   { icon: Loader2,     color: 'text-blue-400',  bg: 'bg-blue-900/30' },
  failed:    { icon: XCircle,     color: 'text-red-400',   bg: 'bg-red-900/30' },
  pending:   { icon: Clock,       color: 'text-yellow-400', bg: 'bg-yellow-900/30' },
  cancelled: { icon: AlertTriangle, color: 'text-gray-400', bg: 'bg-gray-800/50' },
};

const FILTER_OPTIONS = ['all', 'completed', 'running', 'failed', 'pending'];

export default function WorkflowHistory({ workflow, onBack }) {
  const [executions, setExecutions] = useState([]);
  const [loading, setLoading] = useState(true);
  const [filter, setFilter] = useState('all');
  const [selectedExecution, setSelectedExecution] = useState(null);

  useEffect(() => { loadHistory(); }, [workflow?.id, filter]);

  const loadHistory = async () => {
    if (!workflow?.id) return;
    setLoading(true);
    try {
      const params = filter !== 'all' ? `?status=${filter}` : '';
      const resp = await fetch(`/api/workflows/${workflow.id}/executions${params}`);
      const data = await resp.json();
      setExecutions(data.executions || []);
    } catch (err) {
      console.error('Failed to load history:', err);
    } finally {
      setLoading(false);
    }
  };

  const formatDuration = (ms) => {
    if (!ms) return '-';
    if (ms < 1000) return `${ms}ms`;
    if (ms < 60000) return `${(ms / 1000).toFixed(1)}s`;
    return `${Math.floor(ms / 60000)}m ${Math.floor((ms % 60000) / 1000)}s`;
  };

  const formatTime = (ts) => {
    if (!ts) return '-';
    return new Date(ts).toLocaleString();
  };

  if (selectedExecution) {
    return (
      <ExecutionDetails
        execution={selectedExecution}
        workflow={workflow}
        onBack={() => setSelectedExecution(null)}
      />
    );
  }

  return (
    <div className="p-6">
      <div className="flex items-center gap-3 mb-6">
        <button onClick={onBack} className="text-gray-400 hover:text-white">
          <ArrowLeft size={20} />
        </button>
        <div>
          <h2 className="text-xl font-bold text-white">{workflow?.name || 'Workflow'}</h2>
          <p className="text-sm text-gray-400">Execution History</p>
        </div>
        <button onClick={loadHistory} className="ml-auto text-gray-400 hover:text-white">
          <RefreshCw size={16} />
        </button>
      </div>

      <div className="flex gap-2 mb-4">
        {FILTER_OPTIONS.map(f => (
          <button
            key={f}
            onClick={() => setFilter(f)}
            className={`px-3 py-1.5 rounded text-sm capitalize ${
              filter === f ? 'bg-blue-600 text-white' : 'bg-gray-700 text-gray-300 hover:bg-gray-600'
            }`}
          >
            {f}
          </button>
        ))}
      </div>

      {loading ? (
        <div className="text-gray-400 text-center py-12 flex items-center justify-center gap-2">
          <Loader2 size={16} className="animate-spin" /> Loading history...
        </div>
      ) : executions.length === 0 ? (
        <div className="text-gray-400 text-center py-12">
          <p className="text-lg mb-1">No executions yet</p>
          <p className="text-sm">Run this workflow to see execution history</p>
        </div>
      ) : (
        <div className="space-y-2">
          {executions.map(exec => {
            const style = STATUS_STYLES[exec.status] || STATUS_STYLES.pending;
            const StatusIcon = style.icon;
            return (
              <button
                key={exec.id}
                onClick={() => setSelectedExecution(exec)}
                className={`w-full text-left p-4 rounded-lg border border-gray-700 hover:border-gray-600 transition-colors ${style.bg}`}
              >
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-3">
                    <StatusIcon
                      size={16}
                      className={`${style.color} ${exec.status === 'running' ? 'animate-spin' : ''}`}
                    />
                    <div>
                      <div className="flex items-center gap-2">
                        <span className="text-white text-sm font-medium">
                          {exec.id ? `#${exec.id.slice(-8)}` : 'Execution'}
                        </span>
                        <span className={`px-2 py-0.5 rounded text-xs ${style.color} ${style.bg}`}>
                          {exec.status}
                        </span>
                      </div>
                      <div className="flex gap-4 mt-1 text-xs text-gray-500">
                        <span>Trigger: {exec.trigger_type || 'manual'}</span>
                        <span>Started: {formatTime(exec.started_at)}</span>
                        {exec.completed_at && <span>Finished: {formatTime(exec.completed_at)}</span>}
                        {exec.duration_ms != null && <span>Duration: {formatDuration(exec.duration_ms)}</span>}
                        {exec.steps_completed != null && (
                          <span>Steps: {exec.steps_completed}{exec.steps_total ? `/${exec.steps_total}` : ''}</span>
                        )}
                      </div>
                    </div>
                  </div>
                  <span className="text-gray-500 text-xs">Click to view details</span>
                </div>
                {exec.error_message && (
                  <p className="mt-2 text-xs text-red-400 truncate">{exec.error_message}</p>
                )}
              </button>
            );
          })}
        </div>
      )}
    </div>
  );
}
