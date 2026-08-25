import React from 'react';
import { Award, CheckCircle2, TrendingUp } from 'lucide-react';

export function QualityIndicator({ score = 0.0, dimensionScores = {} }) {
  const percentage = Math.round((score || 0.0) * 100);

  const getScoreColor = (val) => {
    if (val >= 0.85) return 'text-emerald-400 border-emerald-500/40 bg-emerald-950/20';
    if (val >= 0.65) return 'text-cyan-300 border-cyan-500/40 bg-cyan-950/20';
    if (val >= 0.45) return 'text-amber-400 border-amber-500/40 bg-amber-950/20';
    return 'text-rose-400 border-rose-500/40 bg-rose-950/20';
  };

  const dimensions = [
    { key: 'correctness', label: 'Correctness' },
    { key: 'task_completion', label: 'Completion' },
    { key: 'requirement_coverage', label: 'Reqs Met' },
    { key: 'evidence_quality', label: 'Evidence' },
    { key: 'consistency', label: 'Consistency' },
  ];

  return (
    <div className="p-3 bg-black/60 border border-white/10 font-mono text-xs">
      <div className="flex items-center justify-between mb-2">
        <div className="flex items-center gap-1.5 text-gray-300 text-[11px] uppercase tracking-wider font-semibold">
          <Award className="w-3.5 h-3.5 text-white/80" />
          <span>Quality Score</span>
        </div>
        <div className={`px-2 py-0.5 border text-xs font-bold ${getScoreColor(score)}`}>
          {percentage}%
        </div>
      </div>

      {/* Dimension Progress Bars */}
      <div className="grid grid-cols-2 gap-x-4 gap-y-2 mt-2 pt-2 border-t border-white/5">
        {dimensions.map(({ key, label }) => {
          const rawVal = dimensionScores?.[key] !== undefined ? dimensionScores[key] : score;
          const dimPercent = Math.round(rawVal * 100);
          return (
            <div key={key} className="flex flex-col gap-1">
              <div className="flex justify-between text-[10px] text-gray-400">
                <span>{label}</span>
                <span className="text-gray-200">{dimPercent}%</span>
              </div>
              <div className="w-full h-1 bg-white/10 rounded-full overflow-hidden">
                <div
                  className={`h-full transition-all duration-500 ${
                    rawVal >= 0.7 ? 'bg-emerald-400' : rawVal >= 0.5 ? 'bg-amber-400' : 'bg-rose-400'
                  }`}
                  style={{ width: `${dimPercent}%` }}
                />
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
