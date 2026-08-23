import React from 'react';
import { Brain, Shield, Sliders, ToggleLeft, ToggleRight } from 'lucide-react';

export function MemorySettings({ settings, onUpdateSettings, loading }) {
  if (!settings) return null;

  const handleToggle = () => {
    onUpdateSettings({ enabled: !settings.enabled });
  };

  return (
    <div className="bg-[#0A0A0A] border border-white/[0.12] p-4 rounded-sm space-y-4">
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-2.5">
          <Brain className="w-5 h-5 text-white" />
          <div>
            <h3 className="font-mono text-xs uppercase tracking-wider text-white font-bold">
              Persistent Memory
            </h3>
            <p className="text-[11px] font-mono text-gray-400">
              Personalized knowledge & preferences across sessions
            </p>
          </div>
        </div>

        <button
          onClick={handleToggle}
          disabled={loading}
          className={`flex items-center gap-2 px-3 py-1.5 font-mono text-xs tracking-wider uppercase border transition-colors ${
            settings.enabled
              ? 'bg-white text-black border-white font-bold hover:bg-gray-200'
              : 'bg-transparent text-gray-400 border-white/20 hover:text-white'
          }`}
        >
          {settings.enabled ? (
            <>
              <ToggleRight className="w-4 h-4" /> Enabled
            </>
          ) : (
            <>
              <ToggleLeft className="w-4 h-4" /> Disabled
            </>
          )}
        </button>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 pt-2 border-t border-white/[0.08] font-mono text-[11px]">
        <div className="flex items-center gap-2 text-gray-400">
          <Shield className="w-3.5 h-3.5 text-emerald-400" />
          <span>Secret Protection: Active</span>
        </div>
        <div className="flex items-center gap-2 text-gray-400">
          <Sliders className="w-3.5 h-3.5 text-blue-400" />
          <span>Min Importance: {Math.round(settings.min_importance * 100)}%</span>
        </div>
        <div className="flex items-center gap-2 text-gray-400">
          <span>Max Recall: {settings.max_memories} entries</span>
        </div>
      </div>
    </div>
  );
}
