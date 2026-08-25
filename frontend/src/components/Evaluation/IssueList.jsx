import React, { useState } from 'react';
import { AlertTriangle, AlertCircle, Info, ChevronDown, ChevronUp } from 'lucide-react';

export function IssueList({ issues = [] }) {
  const [isOpen, setIsOpen] = useState(true);

  if (!issues || issues.length === 0) {
    return null;
  }

  const getSeverityBadge = (severity) => {
    switch ((severity || '').toLowerCase()) {
      case 'critical':
        return 'border-rose-500/50 text-rose-300 bg-rose-950/40';
      case 'high':
        return 'border-amber-500/50 text-amber-300 bg-amber-950/40';
      case 'medium':
        return 'border-yellow-500/50 text-yellow-300 bg-yellow-950/30';
      default:
        return 'border-blue-500/50 text-blue-300 bg-blue-950/30';
    }
  };

  return (
    <div className="mt-2 border border-white/10 bg-black/50 font-mono text-xs overflow-hidden">
      <button
        onClick={() => setIsOpen(!isOpen)}
        className="w-full flex items-center justify-between px-3 py-2 bg-white/[0.03] hover:bg-white/[0.06] transition-colors text-left select-none"
      >
        <div className="flex items-center gap-2 text-amber-300 text-[11px] font-semibold tracking-wider uppercase">
          <AlertTriangle className="w-3.5 h-3.5 text-amber-400" />
          <span>Issues Identified ({issues.length})</span>
        </div>
        {isOpen ? <ChevronUp className="w-3.5 h-3.5 text-gray-400" /> : <ChevronDown className="w-3.5 h-3.5 text-gray-400" />}
      </button>

      {isOpen && (
        <div className="p-2 space-y-1.5 divide-y divide-white/5">
          {issues.map((issue, idx) => (
            <div key={idx} className="pt-1.5 first:pt-0 flex items-start gap-2">
              <span className={`px-1.5 py-0.5 border text-[9px] uppercase tracking-wider font-semibold ${getSeverityBadge(issue.severity)}`}>
                {issue.severity || 'defect'}
              </span>
              <div className="flex-1 min-w-0">
                <p className="text-gray-200 text-[11px] leading-relaxed">{issue.description}</p>
                {issue.suggestedFix && (
                  <p className="text-gray-400 text-[10px] mt-0.5 italic">
                    Fix: {issue.suggestedFix}
                  </p>
                )}
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
