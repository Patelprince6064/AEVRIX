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
    <div className="mt-2 border border-white/10 bg-black/50 font-mono text-xs overflow-hidden">
      <button
        onClick={() => setIsOpen(!isOpen)}
        className="w-full flex items-center justify-between px-3 py-2 bg-white/[0.03] hover:bg-white/[0.06] transition-colors text-left select-none"
      >
        <div className="flex items-center gap-2 text-gray-300 text-[11px] font-semibold tracking-wider uppercase">
          <CheckCircle2 className="w-3.5 h-3.5 text-emerald-400" />
          <span>Claim Verifications ({verifications.length})</span>
        </div>
        {isOpen ? <ChevronUp className="w-3.5 h-3.5 text-gray-400" /> : <ChevronDown className="w-3.5 h-3.5 text-gray-400" />}
      </button>

      {isOpen && (
        <div className="p-2 space-y-1.5 max-h-48 overflow-y-auto divide-y divide-white/5">
          {verifications.map((v, idx) => (
            <div key={idx} className="pt-1.5 first:pt-0 flex items-start gap-2">
              {getStateIcon(v.state)}
              <div className="flex-1 min-w-0">
                <div className="flex items-center justify-between text-[10px] text-gray-400 mb-0.5">
                  <span className="font-semibold text-gray-200 truncate">{v.claim}</span>
                  <span className="uppercase text-[9px] px-1 py-0.2 border border-white/10 bg-white/5">
                    {v.state}
                  </span>
                </div>
                {v.reason && (
                  <p className="text-gray-400 text-[10px] italic">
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
