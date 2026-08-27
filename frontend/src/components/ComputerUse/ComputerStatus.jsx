import React from 'react';

export function ComputerStatus({ session, status }) {
  if (!session && !status) return null;

  const s = status || session || {};
  const elapsed = s.elapsed_seconds || 0;

  return (
    <div className="space-y-3">
      {/* Status Header */}
      <div className="flex items-center justify-between">
        <span className="text-xs font-medium text-gray-400">Session Status</span>
        <StatusBadge status={s.status} />
      </div>

      {/* Metrics */}
      <div className="grid grid-cols-2 gap-2">
        <MetricCard label="Actions" value={s.action_count || 0} max={100} />
        <MetricCard label="Screenshots" value={s.screenshot_count || 0} max={50} />
        <MetricCard label="Navigations" value={s.navigation_count || 0} max={50} />
        <MetricCard label="Time" value={`${Math.floor(elapsed)}s`} />
      </div>

      {/* Current URL */}
      {s.current_url && (
        <div className="text-xs text-gray-500 truncate">
          <span className="text-gray-600">URL: </span>
          <span className="text-blue-400">{s.current_url}</span>
        </div>
      )}

      {/* Progress */}
      {s.plan && (
        <div>
          <div className="flex items-center justify-between text-xs mb-1">
            <span className="text-gray-500">Plan Progress</span>
            <span className="text-gray-400">{s.current_step || 0}/{s.plan.total_steps || 0}</span>
          </div>
          <div className="w-full bg-white/[0.05] rounded-full h-1.5">
            <div
              className="bg-blue-500 h-1.5 rounded-full transition-all"
              style={{ width: `${((s.current_step || 0) / (s.plan.total_steps || 1)) * 100}%` }}
            />
          </div>
        </div>
      )}
    </div>
  );
}

function StatusBadge({ status }) {
  const colors = {
    created: 'bg-gray-600', initializing: 'bg-yellow-600', ready: 'bg-green-600',
    running: 'bg-blue-600', waiting_approval: 'bg-orange-600', paused: 'bg-yellow-600',
    verifying: 'bg-purple-600', completed: 'bg-green-600', failed: 'bg-red-600',
    cancelled: 'bg-gray-600', terminated: 'bg-red-600',
  };
  return (
    <span className={`px-2 py-0.5 text-[10px] font-medium rounded-full text-white ${colors[status] || 'bg-gray-600'}`}>
      {status?.toUpperCase() || 'UNKNOWN'}
    </span>
  );
}

function MetricCard({ label, value, max }) {
  return (
    <div className="bg-white/[0.03] rounded px-2 py-1.5 border border-white/[0.06]">
      <div className="text-[10px] text-gray-500">{label}</div>
      <div className="text-sm font-medium text-gray-300">{value}</div>
      {max && typeof value === 'number' && (
        <div className="w-full bg-white/[0.05] rounded-full h-1 mt-1">
          <div className="bg-gray-600 h-1 rounded-full" style={{ width: `${Math.min((value / max) * 100, 100)}%` }} />
        </div>
      )}
    </div>
  );
}
