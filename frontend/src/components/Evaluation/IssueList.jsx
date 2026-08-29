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
        return 'text-red-400';
      case 'high':
        return 'text-amber-400';
      case 'medium':
        return 'text-yellow-400';
      default:
        return 'text-gray-400';
    }
  };

  return (
    <div className="mt-2 border border-white/[0.06] text-xs overflow-hidden">
      <button
        onClick={() => setIsOpen(!isOpen)}
        className="w-full flex items-center justify-between px-3 py-2 hover:bg-white/[0.02] transition-colors text-left select-none"
      >
        <div className="flex items-center gap-2 text-gray-400 text-[11px]">
          <AlertTriangle className="w-3.5 h-3.5" />
          <span>Issues ({issues.length})</span>
        </div>
        {isOpen ? <ChevronUp className="w-3.5 h-3.5 text-gray-500" /> : <ChevronDown className="w-3.5 h-3.5 text-gray-500" />}
      </button>

      {isOpen && (
        <div className="p-2 space-y-1.5">
          {issues.map((issue, idx) => (
            <div key={idx} className="flex items-start gap-2">
              <span className={`text-[10px] ${getSeverityBadge(issue.severity)}`}>
                {issue.severity || 'issue'}
              </span>
              <div className="flex-1 min-w-0">
                <p className="text-gray-300 text-[11px] leading-relaxed">{issue.description}</p>
                {issue.suggestedFix && (
                  <p className="text-gray-500 text-[10px] mt-0.5">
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
