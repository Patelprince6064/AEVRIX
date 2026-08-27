import React from 'react';
import { XCircle, RefreshCw, Eye } from 'lucide-react';

export function TaskControls({ taskId, status, onCancel, onRetry, onViewDetails }) {
  if (!taskId) return null;

  const isActive = status === 'running' || status === 'waiting';
  const isFailed = status === 'failed';
  const isCompleted = status === 'completed';

  return (
    <div className="flex items-center gap-1.5">
      {isActive && onCancel && (
        <button
          onClick={() => onCancel(taskId)}
          className="flex items-center gap-1 px-2 py-1 rounded text-xs text-red-400 bg-red-400/10 hover:bg-red-400/20 transition-colors"
          title="Cancel task"
        >
          <XCircle size={12} />
          Cancel
        </button>
      )}
      {(isFailed || isCompleted) && onRetry && (
        <button
          onClick={() => onRetry(taskId)}
          className="flex items-center gap-1 px-2 py-1 rounded text-xs text-yellow-400 bg-yellow-400/10 hover:bg-yellow-400/20 transition-colors"
          title="Retry task"
        >
          <RefreshCw size={12} />
          Retry
        </button>
      )}
      {onViewDetails && (
        <button
          onClick={() => onViewDetails(taskId)}
          className="flex items-center gap-1 px-2 py-1 rounded text-xs text-gray-400 bg-white/[0.05] hover:bg-white/[0.08] transition-colors"
          title="View details"
        >
          <Eye size={12} />
          Details
        </button>
      )}
    </div>
  );
}
