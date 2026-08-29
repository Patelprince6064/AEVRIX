import React from 'react';
import { Brain, Shield, Sliders, ToggleLeft, ToggleRight } from 'lucide-react';

export function MemorySettings({ settings, onUpdateSettings, loading }) {
  if (!settings) return null;

  const handleToggle = () => {
    onUpdateSettings({ enabled: !settings.enabled });
  };

  return (
    <div className="bg-[#080808] border border-white/[0.08] p-4 space-y-4">
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-2.5">
          <Brain className="w-5 h-5 text-gray-400" />
          <div>
            <h3 className="text-xs text-white">
              Persistent Memory
            </h3>
            <p className="text-[11px] text-gray-500">
              Personalized knowledge across sessions
            </p>
          </div>
        </div>

        <button
          onClick={handleToggle}
          disabled={loading}
          className={`flex items-center gap-2 px-3 py-1.5 text-xs border transition-colors ${
            settings.enabled
              ? 'bg-white text-black border-white hover:bg-gray-200'
              : 'text-gray-400 border-white/10 hover:text-white'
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

      <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 pt-2 border-t border-white/[0.06] text-[11px]">
        <div className="flex items-center gap-2 text-gray-500">
          <Shield className="w-3.5 h-3.5" />
          <span>Secret Protection: Active</span>
        </div>
        <div className="flex items-center gap-2 text-gray-500">
          <Sliders className="w-3.5 h-3.5" />
          <span>Min Importance: {Math.round(settings.min_importance * 100)}%</span>
        </div>
        <div className="flex items-center gap-2 text-gray-500">
          <span>Max Recall: {settings.max_memories} entries</span>
        </div>
      </div>
    </div>
  );
}
