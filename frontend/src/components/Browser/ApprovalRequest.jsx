import React from 'react';

export function ApprovalRequest({ approval, onApprove, onReject }) {
  const action = approval.action || {};
  return (
    <div className="flex items-center gap-4 p-3 bg-amber-500/5 border border-amber-500/20 mb-2">
      <div className="flex-1">
        <p className="text-xs text-amber-400 font-medium mb-1">Approval Required</p>
        <p className="text-[11px] text-gray-300">
          <span className="text-gray-400">{action.action_type}</span>
          {action.target && <span className="text-gray-500"> → {action.target}</span>}
        </p>
        <p className="text-[10px] text-gray-500 mt-1">{approval.reason}</p>
      </div>
      <div className="flex items-center gap-2">
        <button
          onClick={onApprove}
          className="px-3 py-1.5 text-[11px] font-medium bg-emerald-600 hover:bg-emerald-500 text-white transition-colors"
        >
          Approve
        </button>
        <button
          onClick={onReject}
          className="px-3 py-1.5 text-[11px] font-medium bg-red-600/80 hover:bg-red-500 text-white transition-colors"
        >
          Reject
        </button>
      </div>
    </div>
  );
}
