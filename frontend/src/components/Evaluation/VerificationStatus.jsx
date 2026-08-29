import React from 'react';
import { ShieldCheck, ShieldAlert, Shield, AlertCircle, Loader2 } from 'lucide-react';

export function VerificationStatus({ status = 'pending', score = null }) {
  const normalizedStatus = (status || '').toLowerCase();

  const getStatusConfig = () => {
    switch (normalizedStatus) {
      case 'pass':
        return {
          icon: ShieldCheck,
          label: 'Passed',
          containerClass: 'border-emerald-500/30 text-emerald-400',
          dotClass: 'bg-emerald-400',
        };
      case 'fail':
        return {
          icon: ShieldAlert,
          label: 'Failed',
          containerClass: 'border-red-500/30 text-red-400',
          dotClass: 'bg-red-400',
        };
      case 'needs_revision':
        return {
          icon: AlertCircle,
          label: 'Needs Revision',
          containerClass: 'border-amber-500/30 text-amber-400',
          dotClass: 'bg-amber-400',
        };
      case 'uncertain':
        return {
          icon: Shield,
          label: 'Uncertain',
          containerClass: 'border-purple-500/30 text-purple-400',
          dotClass: 'bg-purple-400',
        };
      case 'verifying':
      case 'pending':
      default:
        return {
          icon: Loader2,
          label: 'Evaluating...',
          containerClass: 'border-white/20 text-gray-300 animate-pulse',
          dotClass: 'bg-white animate-ping',
        };
    }
  };

  const config = getStatusConfig();
  const Icon = config.icon;

  return (
    <div className={`inline-flex items-center gap-1.5 px-2 py-0.5 border text-[10px] transition-all ${config.containerClass}`}>
      <span className={`w-1.5 h-1.5 rounded-full ${config.dotClass}`} />
      <Icon className={`w-3 h-3 ${normalizedStatus === 'verifying' || normalizedStatus === 'pending' ? 'animate-spin' : ''}`} />
      <span>{config.label}</span>
      {score !== null && typeof score === 'number' && (
        <span className="ml-1 text-[10px] opacity-70">
          {(score * 100).toFixed(0)}%
        </span>
      )}
    </div>
  );
}
