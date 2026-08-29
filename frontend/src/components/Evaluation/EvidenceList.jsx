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
    <div className="mt-2 border border-white/[0.06] text-xs overflow-hidden">
      <button
        onClick={() => setIsOpen(!isOpen)}
        className="w-full flex items-center justify-between px-3 py-2 hover:bg-white/[0.02] transition-colors text-left select-none"
      >
        <div className="flex items-center gap-2 text-gray-400 text-[11px]">
          <Database className="w-3.5 h-3.5" />
          <span>Evidence ({evidence.length})</span>
        </div>
        {isOpen ? <ChevronUp className="w-3.5 h-3.5 text-gray-500" /> : <ChevronDown className="w-3.5 h-3.5 text-gray-500" />}
      </button>

      {isOpen && (
        <div className="p-2 space-y-1.5 max-h-48 overflow-y-auto">
          {evidence.map((ev, idx) => {
            const Icon = getEvidenceIcon(ev.evidence_type);
            return (
              <div key={idx} className="flex items-start gap-2">
                <Icon className="w-3.5 h-3.5 text-gray-500 shrink-0 mt-0.5" />
                <div className="flex-1 min-w-0">
                  <div className="flex items-center justify-between text-[10px] mb-0.5">
                    <span className="text-gray-300 truncate">{ev.source || 'Tool Output'}</span>
                    <span className="text-gray-500 ml-2">{(ev.confidence * 100).toFixed(0)}%</span>
                  </div>
                  <p className="text-gray-400 text-[11px] line-clamp-2 bg-[#050505] p-1.5 border border-white/[0.04]">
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
