import React, { useState } from 'react';
import { Shield, Check, X } from 'lucide-react';

const riskStyles = {
  low: 'bg-green-400/10 text-green-400 border-green-400/20',
  medium: 'bg-yellow-400/10 text-yellow-400 border-yellow-400/20',
  high: 'bg-red-400/10 text-red-400 border-red-400/20',
};

export function ApprovalDialog({ approval, onApprove, onReject, onClose }) {
  const [reason, setReason] = useState('');

  if (!approval) return null;

  const riskClass = riskStyles[approval.risk_level] || riskStyles.medium;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-sm">
      <div className="bg-[#111] border border-white/[0.12] rounded-lg w-full max-w-md p-6 shadow-xl">
        <div className="flex items-center gap-3 mb-4">
          <div className="p-2 rounded-lg bg-yellow-400/10">
            <Shield size={20} className="text-yellow-400" />
          </div>
          <div>
            <h2 className="text-base font-semibold text-[#F5F5F5]">Approval Required</h2>
            <p className="text-xs text-gray-400">Human review needed for this action</p>
          </div>
        </div>

        <div className="space-y-3 mb-4">
          <div className="p-3 rounded-lg bg-white/[0.03] border border-white/[0.08]">
            <p className="text-xs text-gray-500 mb-1">Action</p>
            <p className="text-sm text-[#F5F5F5]">{approval.action || 'No description'}</p>
          </div>

          {approval.reason && (
            <div className="p-3 rounded-lg bg-white/[0.03] border border-white/[0.08]">
              <p className="text-xs text-gray-500 mb-1">Reason</p>
              <p className="text-sm text-[#F5F5F5]">{approval.reason}</p>
            </div>
          )}

          <div className="flex items-center gap-2">
            <span className="text-xs text-gray-500">Risk:</span>
            <span className={`text-xs px-2 py-0.5 rounded-full border ${riskClass}`}>
              {approval.risk_level || 'medium'}
            </span>
          </div>
        </div>

        <textarea
          className="w-full bg-white/[0.03] border border-white/[0.08] rounded-lg p-2.5 text-sm text-[#F5F5F5] placeholder-gray-500 resize-none mb-4 focus:outline-none focus:border-white/[0.2]"
          rows={2}
          placeholder="Optional comment..."
          value={reason}
          onChange={(e) => setReason(e.target.value)}
        />

        <div className="flex justify-end gap-2">
          <button
            onClick={() => onReject?.(approval.id, reason)}
            className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-sm text-red-400 bg-red-400/10 hover:bg-red-400/20 transition-colors"
          >
            <X size={14} />
            Reject
          </button>
          <button
            onClick={() => onApprove?.(approval.id, reason)}
            className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-sm text-green-400 bg-green-400/10 hover:bg-green-400/20 transition-colors"
          >
            <Check size={14} />
            Approve
          </button>
        </div>
      </div>
    </div>
  );
}
