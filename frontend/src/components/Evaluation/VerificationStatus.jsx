import React from 'react';
import { ShieldCheck, ShieldAlert, Shield, AlertCircle, Loader2 } from 'lucide-react';

export function VerificationStatus({ status = 'pending', score = null }) {
  const normalizedStatus = (status || '').toLowerCase();

  const getStatusConfig = () => {
    switch (normalizedStatus) {
      case 'pass':
        return {
          icon: ShieldCheck,
          label: 'VERIFIED & PASSED',
          containerClass: 'border-emerald-500/40 bg-emerald-950/20 text-emerald-300',
          dotClass: 'bg-emerald-400 shadow-[0_0_8px_rgba(52,211,153,0.6)]',
        };
      case 'fail':
        return {
          icon: ShieldAlert,
          label: 'VERIFICATION FAILED',
          containerClass: 'border-rose-500/40 bg-rose-950/20 text-rose-300',
          dotClass: 'bg-rose-400 shadow-[0_0_8px_rgba(244,63,94,0.6)]',
        };
      case 'needs_revision':
        return {
          icon: AlertCircle,
          label: 'REVISION REQUIRED',
          containerClass: 'border-amber-500/40 bg-amber-950/20 text-amber-300',
          dotClass: 'bg-amber-400 shadow-[0_0_8px_rgba(251,191,36,0.6)]',
        };
      case 'uncertain':
        return {
          icon: Shield,
          label: 'UNCERTAIN / UNVERIFIED',
          containerClass: 'border-purple-500/40 bg-purple-950/20 text-purple-300',
          dotClass: 'bg-purple-400 shadow-[0_0_8px_rgba(192,132,252,0.6)]',
        };
      case 'verifying':
      case 'pending':
      default:
        return {
          icon: Loader2,
          label: 'EVALUATING OUTPUT...',
          containerClass: 'border-white/30 bg-white/5 text-gray-200 animate-pulse',
          dotClass: 'bg-cyan-400 animate-ping',
        };
    }
  };

  const config = getStatusConfig();
  const Icon = config.icon;

  return (
    <div className={`inline-flex items-center gap-2 px-2.5 py-1 border text-[10px] font-mono tracking-wider uppercase transition-all ${config.containerClass}`}>
      <span className={`w-1.5 h-1.5 rounded-full ${config.dotClass}`} />
      <Icon className={`w-3 h-3 ${normalizedStatus === 'verifying' || normalizedStatus === 'pending' ? 'animate-spin' : ''}`} />
      <span className="font-semibold">{config.label}</span>
      {score !== null && typeof score === 'number' && (
        <span className="ml-1 px-1.5 py-0.2 bg-black/40 border border-white/10 rounded text-[9px]">
          {(score * 100).toFixed(0)}%
        </span>
      )}
    </div>
  );
}
