import React, { useState } from 'react';
import { Database, Globe, FileCode, CheckCircle2, ChevronDown, ChevronUp } from 'lucide-react';

export function EvidenceList({ evidence = [] }) {
  const [isOpen, setIsOpen] = useState(false);

  if (!evidence || evidence.length === 0) {
    return null;
  }

  const getEvidenceIcon = (type) => {
    switch (type) {
      case 'web_source':
        return Globe;
      case 'code_output':
        return FileCode;
      default:
        return Database;
    }
  };

  return (
    <div className="mt-2 border border-white/10 bg-black/50 font-mono text-xs overflow-hidden">
      <button
        onClick={() => setIsOpen(!isOpen)}
        className="w-full flex items-center justify-between px-3 py-2 bg-white/[0.03] hover:bg-white/[0.06] transition-colors text-left select-none"
      >
        <div className="flex items-center gap-2 text-cyan-300 text-[11px] font-semibold tracking-wider uppercase">
          <Database className="w-3.5 h-3.5 text-cyan-400" />
          <span>Evidence Sources ({evidence.length})</span>
        </div>
        {isOpen ? <ChevronUp className="w-3.5 h-3.5 text-gray-400" /> : <ChevronDown className="w-3.5 h-3.5 text-gray-400" />}
      </button>

      {isOpen && (
        <div className="p-2 space-y-1.5 max-h-48 overflow-y-auto divide-y divide-white/5">
          {evidence.map((ev, idx) => {
            const Icon = getEvidenceIcon(ev.evidence_type);
            return (
              <div key={idx} className="pt-1.5 first:pt-0 flex items-start gap-2">
                <Icon className="w-3.5 h-3.5 text-gray-400 shrink-0 mt-0.5" />
                <div className="flex-1 min-w-0">
                  <div className="flex items-center justify-between text-[10px] text-gray-400 mb-0.5">
                    <span className="font-semibold text-gray-300 truncate">{ev.source || 'Tool Output'}</span>
                    <span className="text-[9px] text-gray-400">Confidence: {(ev.confidence * 100).toFixed(0)}%</span>
                  </div>
                  <p className="text-gray-300 text-[11px] line-clamp-2 bg-black/40 p-1 rounded border border-white/5 font-mono">
                    {ev.content}
                  </p>
                </div>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
