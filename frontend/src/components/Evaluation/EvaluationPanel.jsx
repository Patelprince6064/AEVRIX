import React from 'react';
import { VerificationStatus } from './VerificationStatus';
import { QualityIndicator } from './QualityIndicator';
import { IssueList } from './IssueList';
import { EvidenceList } from './EvidenceList';
import { VerificationDetails } from './VerificationDetails';
import { RetryIndicator } from './RetryIndicator';

export function EvaluationPanel({
  evaluation = null,
  isEvaluating = false,
  retryState = null,
}) {
  if (!evaluation && !isEvaluating && !retryState) {
    return null;
  }

  const status = evaluation?.status || (isEvaluating ? 'verifying' : 'pass');
  const overallScore = evaluation?.score?.overall_score ?? evaluation?.quality_score ?? null;
  const dimensionScores = evaluation?.score ?? {};
  const issues = evaluation?.issues || [];
  const verifications = evaluation?.verifications || [];
  const summary = evaluation?.summary;

  return (
    <div className="mt-3 pt-3 border-t border-white/10 space-y-2.5 font-mono">
      {/* Active Retry Notification if any */}
      {retryState && (
        <RetryIndicator
          attempt={retryState.attempt || 1}
          maxAttempts={retryState.maxAttempts || 3}
          reason={retryState.reason}
        />
      )}

      {/* Header bar with Status Badge */}
      <div className="flex items-center justify-between">
        <span className="text-[11px] font-semibold uppercase tracking-wider text-gray-400">
          Self-Evaluation & Quality Verification
        </span>
        <VerificationStatus status={status} score={overallScore} />
      </div>

      {/* Summary message */}
      {summary && (
        <p className="text-[11px] text-gray-300 bg-white/[0.02] p-2 border border-white/5 rounded">
          {summary}
        </p>
      )}

      {/* Quality Indicator Breakdown */}
      {overallScore !== null && (
        <QualityIndicator score={overallScore} dimensionScores={dimensionScores} />
      )}

      {/* Issues List */}
      <IssueList issues={issues} />

      {/* Verification Breakdown */}
      <VerificationDetails verifications={verifications} />
    </div>
  );
}

export {
  VerificationStatus,
  QualityIndicator,
  IssueList,
  EvidenceList,
  VerificationDetails,
  RetryIndicator,
};
