import React from 'react';

const STEPS = [
  { label: 'Generate', mono: 'gen()' },
  { label: 'Evaluate', mono: 'eval()' },
  { label: 'Verify', mono: 'verify()', accent: true },
  { label: 'Correct', mono: 'fix()' },
  { label: 'Verify Again', mono: 'verify()', accent: true },
  { label: 'Final Result', mono: 'result()' },
];

export default function Verification() {
  return (
    <section className="py-24 px-4 section-reveal">
      <div className="max-w-3xl mx-auto space-y-16">
        <h2 className="font-display font-bold text-3xl md:text-4xl leading-tight tracking-tight text-center">
          Generation Isn't the{' '}
          <span className="nova-accent-text">Finish Line</span>.
        </h2>

        {/* Desktop: horizontal flow */}
        <div className="hidden md:flex items-center justify-center gap-3">
          {STEPS.map((step, i) => (
            <React.Fragment key={step.label}>
              <div
                className={`nova-card rounded-xl px-5 py-4 text-center transition-all duration-300 min-w-[120px] ${
                  step.accent
                    ? 'border-nova-accent/30 bg-nova-accent/[0.05] hover:border-nova-accent/60'
                    : ''
                }`}
              >
                <p className="text-[10px] uppercase tracking-[0.18em] text-nova-textMuted mb-1.5">
                  {step.label}
                </p>
                <p className="font-mono text-sm text-nova-text">{step.mono}</p>
              </div>
              {i < STEPS.length - 1 && (
                <span className="text-nova-textMuted text-lg select-none shrink-0">
                  →
                </span>
              )}
            </React.Fragment>
          ))}
        </div>

        {/* Mobile: vertical flow */}
        <div className="flex md:hidden flex-col items-center gap-3">
          {STEPS.map((step, i) => (
            <React.Fragment key={step.label}>
              <div
                className={`nova-card rounded-xl px-5 py-4 text-center w-full transition-all duration-300 ${
                  step.accent
                    ? 'border-nova-accent/30 bg-nova-accent/[0.05]'
                    : ''
                }`}
              >
                <p className="text-[10px] uppercase tracking-[0.18em] text-nova-textMuted mb-1.5">
                  {step.label}
                </p>
                <p className="font-mono text-sm text-nova-text">{step.mono}</p>
              </div>
              {i < STEPS.length - 1 && (
                <span className="text-nova-textMuted text-lg select-none">
                  ↓
                </span>
              )}
            </React.Fragment>
          ))}
        </div>

        <p className="text-nova-textSecondary text-base md:text-lg leading-relaxed text-center">
          AEVRIX is designed to validate important outputs rather than blindly trust the first generated response.
        </p>
      </div>
    </section>
  );
}
