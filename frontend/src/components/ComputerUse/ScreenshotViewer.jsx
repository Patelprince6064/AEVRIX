import React from 'react';

export function ScreenshotViewer({ screenshots = [] }) {
  if (screenshots.length === 0) {
    return (
      <div className="text-center py-6 text-gray-600 text-xs">
        No screenshots captured
      </div>
    );
  }

  return (
    <div className="space-y-2">
      <div className="text-xs text-gray-500">{screenshots.length} screenshot(s)</div>
      <div className="grid grid-cols-2 gap-2">
        {screenshots.slice(-6).map((shot, i) => (
          <div key={shot.screenshot_id || i} className="aspect-video bg-white/[0.03] border border-white/[0.06] rounded flex items-center justify-center text-[10px] text-gray-500">
            <div className="text-center">
              <div>{shot.metadata?.description || 'Screenshot'}</div>
              <div className="text-gray-600 mt-0.5">{shot.created_at?.slice(11, 19)}</div>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
