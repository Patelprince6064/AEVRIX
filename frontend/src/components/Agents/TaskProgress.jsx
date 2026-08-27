import React from 'react';

export function TaskProgress({ total, completed, failed, running }) {
  const safeTotal = total || 0;
  const safeCompleted = completed || 0;
  const safeFailed = failed || 0;
  const safeRunning = running || 0;

  if (safeTotal === 0) return null;

  const completedPct = (safeCompleted / safeTotal) * 100;
  const failedPct = (safeFailed / safeTotal) * 100;
  const runningPct = (safeRunning / safeTotal) * 100;
  const donePct = completedPct + failedPct;

  return (
    <div className="space-y-1.5">
      <div className="flex items-center justify-between text-xs text-gray-400">
        <span>{safeCompleted + safeFailed + safeRunning} of {safeTotal}</span>
        <span>{Math.round(completedPct)}% complete</span>
      </div>
      <div className="h-1.5 bg-white/[0.06] rounded-full overflow-hidden flex">
        {safeCompleted > 0 && (
          <div
            className="h-full bg-green-400 transition-all duration-300"
            style={{ width: `${completedPct}%` }}
          />
        )}
        {safeRunning > 0 && (
          <div
            className="h-full bg-blue-400 transition-all duration-300"
            style={{ width: `${runningPct}%` }}
          />
        )}
        {safeFailed > 0 && (
          <div
            className="h-full bg-red-400 transition-all duration-300"
            style={{ width: `${failedPct}%` }}
          />
        )}
      </div>
    </div>
  );
}
