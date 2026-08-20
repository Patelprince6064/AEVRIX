import React from 'react';
import { AlertCircle, CheckCircle, Info, X } from 'lucide-react';

export function Toast({ message, type = 'error', onClose }) {
  if (!message) return null;

  const typeConfig = {
    error: {
      bg: 'bg-red-950/90 border-red-800 text-red-200',
      icon: <AlertCircle className="w-4 h-4 text-red-400 shrink-0" />,
    },
    success: {
      bg: 'bg-emerald-950/90 border-emerald-800 text-emerald-200',
      icon: <CheckCircle className="w-4 h-4 text-emerald-400 shrink-0" />,
    },
    info: {
      bg: 'bg-blue-950/90 border-blue-800 text-blue-200',
      icon: <Info className="w-4 h-4 text-blue-400 shrink-0" />,
    },
  };

  const current = typeConfig[type] || typeConfig.info;

  return (
    <div
      className={`fixed bottom-5 right-5 z-50 flex items-center gap-3 px-4 py-3 border rounded-xl shadow-xl backdrop-blur-md text-sm animate-fade-in ${current.bg}`}
    >
      {current.icon}
      <span className="flex-1 font-medium">{message}</span>
      {onClose && (
        <button
          onClick={onClose}
          className="p-1 rounded-md hover:bg-white/10 transition-colors"
        >
          <X className="w-3.5 h-3.5" />
        </button>
      )}
    </div>
  );
}
