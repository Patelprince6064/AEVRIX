import React from 'react';
import { Activity, CheckCircle, XCircle, Clock, Loader } from 'lucide-react';

const statusStyles = {
  idle: { icon: Clock, color: 'text-gray-400', label: 'Idle' },
  running: { icon: Loader, color: 'text-blue-400', label: 'Running' },
  completed: { icon: CheckCircle, color: 'text-green-400', label: 'Completed' },
  failed: { icon: XCircle, color: 'text-red-400', label: 'Failed' },
};

export function AgentStatus({ status, taskCount, completedCount, failedCount }) {
  const config = statusStyles[status] || statusStyles.idle;
  const Icon = config.icon;
  const safeTaskCount = taskCount || 0;
  const safeCompleted = completedCount || 0;
  const safeFailed = failedCount || 0;
  const running = Math.max(0, safeTaskCount - safeCompleted - safeFailed);

  return (
    <div className="bg-[#050505] border border-white/[0.12] rounded-lg p-4">
      <div className="flex items-center justify-between mb-3">
        <div className="flex items-center gap-2">
          <Activity size={16} className="text-gray-400" />
          <h3 className="text-sm font-medium text-gray-400">Orchestration</h3>
        </div>
        <div className={`flex items-center gap-1.5 ${config.color}`}>
          <Icon size={14} className={status === 'running' ? 'animate-spin' : ''} />
          <span className="text-sm font-medium">{config.label}</span>
        </div>
      </div>

      <div className="grid grid-cols-4 gap-3">
        <div className="text-center">
          <p className="text-lg font-semibold text-[#F5F5F5]">{safeTaskCount}</p>
          <p className="text-xs text-gray-500">Total</p>
        </div>
        <div className="text-center">
          <p className="text-lg font-semibold text-green-400">{safeCompleted}</p>
          <p className="text-xs text-gray-500">Done</p>
        </div>
        <div className="text-center">
          <p className="text-lg font-semibold text-blue-400">{running}</p>
          <p className="text-xs text-gray-500">Running</p>
        </div>
        <div className="text-center">
          <p className="text-lg font-semibold text-red-400">{safeFailed}</p>
          <p className="text-xs text-gray-500">Failed</p>
        </div>
      </div>
    </div>
  );
}
