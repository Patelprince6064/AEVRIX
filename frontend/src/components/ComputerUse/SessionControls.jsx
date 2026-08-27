import React from 'react';

export function SessionControls({ session, onStart, onPause, onResume, onCancel, onTerminate }) {
  if (!session) return null;

  const status = session.status;
  const canStart = status === 'created';
  const canPause = status === 'running';
  const canResume = status === 'paused';
  const canCancel = ['running', 'ready', 'paused', 'waiting_approval'].includes(status);
  const canTerminate = status !== 'terminated' && status !== 'destroyed';

  return (
    <div className="flex flex-wrap gap-2">
      {canStart && (
        <button onClick={onStart} className="px-3 py-1.5 text-xs bg-green-600 text-white rounded hover:bg-green-500">
          Start
        </button>
      )}
      {canPause && (
        <button onClick={onPause} className="px-3 py-1.5 text-xs bg-yellow-600 text-white rounded hover:bg-yellow-500">
          Pause
        </button>
      )}
      {canResume && (
        <button onClick={onResume} className="px-3 py-1.5 text-xs bg-blue-600 text-white rounded hover:bg-blue-500">
          Resume
        </button>
      )}
      {canCancel && (
        <button onClick={onCancel} className="px-3 py-1.5 text-xs bg-red-600/80 text-white rounded hover:bg-red-500">
          Cancel
        </button>
      )}
      {canTerminate && (
        <button onClick={onTerminate} className="px-3 py-1.5 text-xs bg-red-800/80 text-white rounded hover:bg-red-700">
          Terminate
        </button>
      )}
    </div>
  );
}
