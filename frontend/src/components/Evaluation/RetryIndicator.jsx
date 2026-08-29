import React from 'react';
import { RefreshCw } from 'lucide-react';

export function RetryIndicator({ attempt = 1, maxAttempts = 3, reason = '' }) {
  return (
    <div className="flex items-center justify-between px-3 py-1.5 border border-amber-500/30 text-amber-400 text-xs my-2">
      <div className="flex items-center gap-2">
        <RefreshCw className="w-3.5 h-3.5 animate-spin" />
        <span className="text-[11px]">
          Retrying ({attempt}/{maxAttempts})
        </span>
      </div>
      {reason && (
        <span className="text-[10px] text-amber-400/70 truncate max-w-xs">
          {reason}
        </span>
      )}
    </div>
  );
}
