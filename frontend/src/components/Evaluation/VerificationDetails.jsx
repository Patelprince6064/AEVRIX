import React, { useState } from 'react';
import { CheckCircle2, XCircle, HelpCircle, ChevronDown, ChevronUp } from 'lucide-react';

export function VerificationDetails({ verifications = [] }) {
  const [isOpen, setIsOpen] = useState(false);

  if (!verifications || verifications.length === 0) {
    return null;
  }

  const getStateIcon = (state) => {
    switch ((state || '').toLowerCase()) {
      case 'verified':
        return <CheckCircle2 className="w-3.5 h-3.5 text-emerald-400 shrink-0" />;
      case 'contradicted':
      case 'unsupported':
        return <XCircle className="w-3.5 h-3.5 text-rose-400 shrink-0" />;
      default:
        return <HelpCircle className="w-3.5 h-3.5 text-purple-400 shrink-0" />;
    }
  };

  return (
    <div className="mt-2 border border-white/[0.06] text-xs overflow-hidden">
      <button
        onClick={() => setIsOpen(!isOpen)}
        className="w-full flex items-center justify-between px-3 py-2 hover:bg-white/[0.02] transition-colors text-left select-none"
      >
        <div className="flex items-center gap-2 text-gray-400 text-[11px]">
          <CheckCircle2 className="w-3.5 h-3.5" />
          <span>Verifications ({verifications.length})</span>
        </div>
        {isOpen ? <ChevronUp className="w-3.5 h-3.5 text-gray-500" /> : <ChevronDown className="w-3.5 h-3.5 text-gray-500" />}
      </button>

      {isOpen && (
        <div className="p-2 space-y-1.5 max-h-48 overflow-y-auto">
          {verifications.map((v, idx) => (
            <div key={idx} className="flex items-start gap-2">
              {getStateIcon(v.state)}
              <div className="flex-1 min-w-0">
                <div className="flex items-center justify-between text-[10px] mb-0.5">
                  <span className="text-gray-300 truncate">{v.claim}</span>
                  <span className="text-[9px] text-gray-500 ml-2">
                    {v.state}
                  </span>
                </div>
                {v.reason && (
                  <p className="text-gray-500 text-[10px]">
                    {v.reason}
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
