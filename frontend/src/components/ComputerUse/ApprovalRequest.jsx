import React from 'react';

export function ApprovalRequest({ approval, onApprove, onReject }) {
  if (!approval) return null;

  const riskColors = {
    read_only: 'text-gray-400', low: 'text-green-400', medium: 'text-yellow-400',
    high: 'text-orange-400', critical: 'text-red-400',
  };

  return (
    <div className="border border-orange-500/30 rounded-lg bg-orange-900/10 p-4">
      <div className="flex items-center gap-2 mb-3">
        <svg className="w-5 h-5 text-orange-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5}
            d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-2.5L13.732 4c-.77-.833-1.964-.833-2.732 0L4.082 16.5c-.77.833.192 2.5 1.732 2.5z" />
        </svg>
        <h3 className="text-sm font-medium text-orange-300">Approval Required</h3>
      </div>

      <div className="space-y-2 text-xs mb-4">
        <div>
          <span className="text-gray-500">Action: </span>
          <span className="text-gray-300">{approval.action_type || 'Unknown'}</span>
        </div>
        {approval.description && (
          <div>
            <span className="text-gray-500">Description: </span>
            <span className="text-gray-300">{approval.description}</span>
          </div>
        )}
        <div>
          <span className="text-gray-500">Risk: </span>
          <span className={riskColors[approval.risk_level] || 'text-gray-400'}>
            {approval.risk_level?.toUpperCase()}
          </span>
        </div>
      </div>

      <div className="flex gap-2">
        <button
          onClick={() => onApprove?.(approval.id)}
          className="flex-1 px-3 py-2 text-xs font-medium bg-green-600 text-white rounded hover:bg-green-500 transition-colors"
        >
          Approve
        </button>
        <button
          onClick={() => onReject?.(approval.id)}
          className="flex-1 px-3 py-2 text-xs font-medium bg-red-600/80 text-white rounded hover:bg-red-500 transition-colors"
        >
          Reject
        </button>
      </div>
    </div>
  );
}
