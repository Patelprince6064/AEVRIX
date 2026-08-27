import React, { useState, useEffect } from 'react';
import { computerApi } from '../../services/computerApi';

export function BrowserPreview({ sessionId }) {
  const [screenshots, setScreenshots] = useState([]);
  const [currentUrl, setCurrentUrl] = useState('');
  const [tabs, setTabs] = useState([]);

  useEffect(() => {
    if (!sessionId) return;
    const fetch = async () => {
      try {
        const [shots, status] = await Promise.all([
          computerApi.getScreenshots(sessionId),
          computerApi.getStatus(sessionId),
        ]);
        setScreenshots(shots || []);
        setCurrentUrl(status?.current_url || '');
        setTabs(status?.tabs || []);
      } catch (e) { /* ignore */ }
    };
    fetch();
    const interval = setInterval(fetch, 5000);
    return () => clearInterval(interval);
  }, [sessionId]);

  return (
    <div className="border border-white/[0.08] rounded-lg overflow-hidden bg-[#0a0a0a]">
      {/* URL Bar */}
      <div className="flex items-center gap-2 px-3 py-2 bg-white/[0.03] border-b border-white/[0.06]">
        <div className="flex gap-1">
          <div className="w-2.5 h-2.5 rounded-full bg-red-500/70" />
          <div className="w-2.5 h-2.5 rounded-full bg-yellow-500/70" />
          <div className="w-2.5 h-2.5 rounded-full bg-green-500/70" />
        </div>
        <div className="flex-1 bg-black/40 rounded px-2 py-1 text-xs text-gray-400 truncate">
          {currentUrl || 'No page loaded'}
        </div>
      </div>

      {/* Tabs */}
      {tabs.length > 1 && (
        <div className="flex gap-1 px-2 py-1 bg-white/[0.02] border-b border-white/[0.04]">
          {tabs.map((tab, i) => (
            <div key={tab.tab_id || i} className={`px-2 py-0.5 text-[10px] rounded ${
              tab.active ? 'bg-white/[0.1] text-white' : 'text-gray-500'
            }`}>
              {tab.title || tab.url?.slice(0, 20) || `Tab ${i + 1}`}
            </div>
          ))}
        </div>
      )}

      {/* Screenshot Preview */}
      <div className="aspect-video bg-black/60 flex items-center justify-center">
        {screenshots.length > 0 ? (
          <div className="w-full h-full flex items-center justify-center text-xs text-gray-500">
            Latest screenshot available ({screenshots.length} total)
          </div>
        ) : (
          <div className="text-center text-gray-600">
            <svg className="w-8 h-8 mx-auto mb-2 opacity-30" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1} d="M9.75 17L9 20l-1 1h8l-1-1-.75-3M3 13h18M5 17h14a2 2 0 002-2V5a2 2 0 00-2-2H5a2 2 0 00-2 2v10a2 2 0 002 2z" />
            </svg>
            <p>No browser preview yet</p>
          </div>
        )}
      </div>
    </div>
  );
}
