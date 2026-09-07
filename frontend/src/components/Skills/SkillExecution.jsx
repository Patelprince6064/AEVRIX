import React from 'react';
import { ArrowLeft, CheckCircle, XCircle, Clock, AlertTriangle } from 'lucide-react';

export function SkillExecution({ result, onBack }) {
  const statusColors = {
    completed: 'text-green-400',
    failed: 'text-red-400',
    cancelled: 'text-yellow-400',
    queued: 'text-gray-400',
    running: 'text-blue-400',
  };

  const StatusIcon = ({ status }) => {
    switch (status) {
      case 'completed':
        return <CheckCircle className="w-5 h-5 text-green-400" />;
      case 'failed':
        return <XCircle className="w-5 h-5 text-red-400" />;
      case 'cancelled':
        return <AlertTriangle className="w-5 h-5 text-yellow-400" />;
      default:
        return <Clock className="w-5 h-5 text-gray-400" />;
    }
  };

  return (
    <div>
      <button onClick={onBack} className="flex items-center gap-2 text-gray-400 hover:text-white text-sm mb-4 transition-colors">
        <ArrowLeft className="w-4 h-4" />
        Back to Skills
      </button>

      <div className="bg-white/[0.03] border border-white/[0.08] rounded-xl p-6">
        <div className="flex items-center gap-3 mb-4">
          <StatusIcon status={result.status} />
          <div>
            <h2 className="text-lg font-semibold text-white">
              {result.skill_name || 'Skill Execution'}
            </h2>
            <p className={`text-sm ${statusColors[result.status] || 'text-gray-400'}`}>
              Status: {result.status}
            </p>
          </div>
        </div>

        {result.execution_id && (
          <div className="mb-4 px-3 py-2 rounded-lg bg-white/[0.03] border border-white/[0.06]">
            <span className="text-xs text-gray-500">Execution ID:</span>
            <span className="text-xs text-gray-300 ml-2 font-mono">{result.execution_id}</span>
          </div>
        )}

        {result.duration_ms != null && (
          <div className="mb-4 px-3 py-2 rounded-lg bg-white/[0.03] border border-white/[0.06]">
            <span className="text-xs text-gray-500">Duration:</span>
            <span className="text-xs text-gray-300 ml-2">{(result.duration_ms / 1000).toFixed(2)}s</span>
          </div>
        )}

        {result.error && (
          <div className="mb-4 p-3 bg-red-500/10 border border-red-500/20 rounded-lg">
            <p className="text-xs text-red-400 font-medium mb-1">Error</p>
            <p className="text-sm text-red-300">{result.error}</p>
          </div>
        )}

        {result.result && (
          <div className="mt-4">
            <h3 className="text-sm font-medium text-white mb-2">Result</h3>
            <pre className="p-3 bg-white/[0.03] border border-white/[0.06] rounded-lg text-xs text-gray-300 overflow-x-auto max-h-96 overflow-y-auto font-mono">
              {typeof result.result === 'string' ? result.result : JSON.stringify(result.result, null, 2)}
            </pre>
          </div>
        )}
      </div>
    </div>
  );
}
