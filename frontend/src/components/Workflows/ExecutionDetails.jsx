import React, { useState, useEffect } from 'react';
import { ArrowLeft, CheckCircle, XCircle, Clock, AlertTriangle, RefreshCw, Loader2, Play, SkipForward } from 'lucide-react';

const STATUS_ICONS = {
  completed: <CheckCircle size={16} className="text-green-400" />,
  failed: <XCircle size={16} className="text-red-400" />,
  running: <Loader2 size={16} className="text-blue-400 animate-spin" />,
  pending: <Clock size={16} className="text-gray-500" />,
  skipped: <SkipForward size={16} className="text-yellow-400" />,
  retrying: <RefreshCw size={16} className="text-orange-400 animate-spin" />,
  timed_out: <AlertTriangle size={16} className="text-red-400" />,
  cancelled: <AlertTriangle size={16} className="text-gray-400" />,
  ready: <Play size={16} className="text-cyan-400" />,
};

export default function ExecutionDetails({ execution, onBack }) {
  const [details, setDetails] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => { loadDetails(); }, []);

  const loadDetails = async () => {
    setLoading(true);
    try {
      const resp = await fetch(`/api/workflows/${execution.workflow_id}/executions/${execution.id}`);
      if (resp.ok) {
        const data = await resp.json();
        setDetails(data);
      }
    } catch (err) {
      console.error('Failed to load execution details:', err);
    } finally {
      setLoading(false);
    }
  };

  const stepResults = details?.step_results || {};
  const stepEntries = Object.entries(stepResults);

  const overallStatus = details?.status || execution.status || 'unknown';
  const statusColor = {
    completed: 'text-green-400',
    failed: 'text-red-400',
    running: 'text-blue-400',
    cancelled: 'text-gray-400',
  }[overallStatus] || 'text-gray-400';

  return (
    <div className="p-6">
      <div className="flex items-center gap-3 mb-6">
        <button onClick={onBack} className="text-gray-400 hover:text-white">
          <ArrowLeft size={20} />
        </button>
        <div>
          <h2 className="text-xl font-bold text-white">Execution Details</h2>
          <p className="text-gray-400 text-sm">ID: {execution.id}</p>
        </div>
        <span className={`ml-auto text-sm font-medium ${statusColor}`}>{overallStatus}</span>
      </div>

      {loading ? (
        <div className="text-gray-400 text-center py-12">Loading...</div>
      ) : (
        <div className="space-y-4">
          <div className="grid grid-cols-4 gap-4">
            <div className="bg-gray-800 rounded-lg p-3">
              <p className="text-gray-400 text-xs">Status</p>
              <p className={`font-medium ${statusColor}`}>{overallStatus}</p>
            </div>
            <div className="bg-gray-800 rounded-lg p-3">
              <p className="text-gray-400 text-xs">Trigger</p>
              <p className="text-white font-medium">{execution.trigger_type || 'manual'}</p>
            </div>
            <div className="bg-gray-800 rounded-lg p-3">
              <p className="text-gray-400 text-xs">Version</p>
              <p className="text-white font-medium">v{execution.workflow_version || 1}</p>
            </div>
            <div className="bg-gray-800 rounded-lg p-3">
              <p className="text-gray-400 text-xs">Started</p>
              <p className="text-white font-medium text-xs">
                {execution.started_at ? new Date(execution.started_at).toLocaleString() : '-'}
              </p>
            </div>
          </div>

          {execution.error && (
            <div className="bg-red-900/20 border border-red-700/50 rounded-lg p-3">
              <p className="text-red-400 text-sm font-medium">Error</p>
              <p className="text-red-300 text-sm">{execution.error}</p>
            </div>
          )}

          <div className="bg-gray-800 rounded-lg p-4">
            <h3 className="text-white font-medium mb-3">Step Results ({stepEntries.length})</h3>
            {stepEntries.length === 0 ? (
              <p className="text-gray-500 text-sm">No step results yet</p>
            ) : (
              <div className="space-y-2">
                {stepEntries.map(([stepId, result]) => (
                  <div key={stepId} className="bg-gray-750 rounded border border-gray-600 p-3">
                    <div className="flex items-center gap-2 mb-1">
                      {STATUS_ICONS[result.status] || STATUS_ICONS.pending}
                      <span className="text-white text-sm font-medium">{stepId}</span>
                      <span className={`text-xs px-2 py-0.5 rounded ${
                        result.status === 'completed' ? 'bg-green-900/30 text-green-400' :
                        result.status === 'failed' ? 'bg-red-900/30 text-red-400' :
                        result.status === 'skipped' ? 'bg-yellow-900/30 text-yellow-400' :
                        'bg-gray-600 text-gray-300'
                      }`}>
                        {result.status}
                      </span>
                      {result.attempt > 1 && (
                        <span className="text-xs text-orange-400">attempt {result.attempt}</span>
                      )}
                      {result.duration_seconds > 0 && (
                        <span className="text-xs text-gray-500 ml-auto">{result.duration_seconds.toFixed(1)}s</span>
                      )}
                    </div>
                    {result.error && (
                      <p className="text-red-400 text-xs mt-1">{result.error}</p>
                    )}
                    {result.output && typeof result.output === 'object' && (
                      <details className="mt-2">
                        <summary className="text-xs text-gray-400 cursor-pointer hover:text-gray-300">Show output</summary>
                        <pre className="text-xs text-gray-300 bg-gray-800 rounded p-2 mt-1 overflow-x-auto max-h-40">
                          {JSON.stringify(result.output, null, 2)}
                        </pre>
                      </details>
                    )}
                  </div>
                ))}
              </div>
            )}
          </div>

          {execution.completed_at && (
            <div className="text-center text-gray-500 text-xs">
              Completed: {new Date(execution.completed_at).toLocaleString()}
            </div>
          )}
        </div>
      )}
    </div>
  );
}
