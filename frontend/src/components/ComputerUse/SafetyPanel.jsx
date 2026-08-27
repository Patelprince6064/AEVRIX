import React from 'react';

export function SafetyPanel({ verification, recovery }) {
  return (
    <div className="space-y-3">
      {/* Verification Summary */}
      {verification && (
        <div>
          <h4 className="text-xs font-medium text-gray-500 mb-1">Verification</h4>
          <div className="grid grid-cols-2 gap-2 text-xs">
            <div className="bg-white/[0.03] rounded px-2 py-1.5 border border-white/[0.06]">
              <div className="text-gray-500">Total</div>
              <div className="text-gray-300">{verification.total_actions || 0}</div>
            </div>
            <div className="bg-white/[0.03] rounded px-2 py-1.5 border border-white/[0.06]">
              <div className="text-gray-500">Verified</div>
              <div className="text-green-400">{verification.verified_actions || 0}</div>
            </div>
          </div>
          <div className="mt-1">
            <div className="w-full bg-white/[0.05] rounded-full h-1">
              <div
                className="bg-green-500 h-1 rounded-full"
                style={{ width: `${(verification.verification_rate || 0) * 100}%` }}
              />
            </div>
          </div>
        </div>
      )}

      {/* Recovery History */}
      {recovery && recovery.length > 0 && (
        <div>
          <h4 className="text-xs font-medium text-gray-500 mb-1">Recovery</h4>
          <div className="space-y-1">
            {recovery.slice(-5).map((r, i) => (
              <div key={i} className="text-[10px] px-2 py-1 bg-yellow-900/10 border border-yellow-800/20 rounded text-yellow-400">
                {r.strategy}: {r.error?.slice(0, 80)}
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Safety Info */}
      <div className="text-[10px] text-gray-600 space-y-1">
        <p>Actions are validated before execution.</p>
        <p>Sensitive actions require approval.</p>
        <p>CAPTCHA/MFA require human intervention.</p>
      </div>
    </div>
  );
}
