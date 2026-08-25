import React from 'react';
import { RefreshCw, AlertCircle } from 'lucide-react';

export function RetryIndicator({ attempt = 1, maxAttempts = 3, reason = '' }) {
  return (
    <div className="flex items-center justify-between px-3 py-1.5 border border-amber-500/40 bg-amber-950/20 text-amber-300 font-mono text-xs my-2">
      <div className="flex items-center gap-2">
        <RefreshCw className="w-3.5 h-3.5 animate-spin text-amber-400" />
        <span className="font-semibold uppercase tracking-wider text-[11px]">
          Self-Correction Active (Attempt {attempt} of {maxAttempts})
        </span>
      </div>
      {reason && (
        <span className="text-[10px] text-amber-400/80 truncate max-w-xs">
          {reason}
        </span>
      )}
    </div>
  );
}
