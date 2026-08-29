import React, { useState, useEffect, useRef } from 'react';

const TRADITIONAL_STEPS = ['Question', 'Answer', 'You do the work'];
const NOVA_STEPS = ['Goal', 'Understand', 'Plan', 'Use Tools', 'Execute', 'Verify', 'Complete'];

export default function Philosophy() {
  const [activeNovaStep, setActiveNovaStep] = useState(-1);
  const [isVisible, setIsVisible] = useState(false);
  const sectionRef = useRef(null);

  useEffect(() => {
    const observer = new IntersectionObserver(
      (entries) => {
        entries.forEach((entry) => {
          if (entry.isIntersecting && !isVisible) {
            setIsVisible(true);
            // Start NOVA pipeline animation
            let stepIndex = 0;
            const animateStep = () => {
              if (stepIndex < NOVA_STEPS.length) {
                setActiveNovaStep(stepIndex);
                stepIndex++;
                setTimeout(animateStep, 400);
              } else {
                // Loop after completion
                setTimeout(() => {
                  setActiveNovaStep(-1);
                  stepIndex = 0;
                  setTimeout(animateStep, 800);
                }, 3000);
              }
            };
            setTimeout(animateStep, 500);
          }
        });
      },
      { threshold: 0.3 }
    );

    if (sectionRef.current) {
      observer.observe(sectionRef.current);
    }

    return () => observer.disconnect();
  }, [isVisible]);

  return (
    <section id="features" ref={sectionRef} className="section-reveal py-24 px-4">
      <div className="max-w-6xl mx-auto space-y-20">
        {/* Headline */}
        <div className="text-center">
          <h2 className="font-display font-bold text-3xl md:text-4xl leading-tight tracking-tight">
            AI Has Learned to Answer. AEVRIX Is{' '}
            <span className="nova-accent-text">Built to Act</span>
          </h2>
        </div>

        {/* Two-column comparison */}
        <div className="grid md:grid-cols-2 gap-8 md:gap-12">
          {/* LEFT — Traditional AI */}
          <div className="space-y-6">
            <p className="text-xs uppercase tracking-[0.2em] font-bold text-nova-textMuted">
              Traditional AI
            </p>
            <div className="nova-card rounded-2xl p-8 flex flex-col items-center">
              {TRADITIONAL_STEPS.map((step, i) => (
                <React.Fragment key={step}>
                  <div className="w-full max-w-xs px-5 py-3 rounded-xl text-center text-sm text-nova-textSecondary font-medium border border-white/[0.06] bg-white/[0.02] transition-all duration-300">
                    {step}
                  </div>
                  {i < TRADITIONAL_STEPS.length - 1 && (
                    <span className="text-nova-textMuted text-lg my-1 select-none">↓</span>
                  )}
                </React.Fragment>
              ))}
            </div>
          </div>

          {/* RIGHT — NOVA */}
          <div className="space-y-6">
            <p className="text-xs uppercase tracking-[0.2em] font-bold text-nova-accent">
              AEVRIX
            </p>
            <div className="nova-card rounded-2xl p-8 flex flex-col items-center border-accent/20 relative overflow-hidden">
              {/* Animated glow background */}
              <div
                className="absolute inset-0 bg-gradient-to-b from-nova-accent/5 to-transparent transition-opacity duration-500 pointer-events-none"
                style={{ opacity: activeNovaStep >= 0 ? 1 : 0 }}
              />

              {NOVA_STEPS.map((step, i) => {
                const isActive = i === activeNovaStep;
                const isPast = i < activeNovaStep;

                return (
                  <React.Fragment key={step}>
                    <div
                      className={`w-full max-w-xs px-5 py-3 rounded-xl text-center text-sm font-medium border transition-all duration-400 relative ${
                        isActive
                          ? 'text-nova-text border-nova-accent/50 bg-nova-accent/[0.1] shadow-[0_0_20px_rgba(139,92,246,0.2)]'
                          : isPast
                          ? 'text-nova-textSecondary border-nova-accent/30 bg-nova-accent/[0.05]'
                          : 'text-nova-textMuted border-nova-accent/10 bg-nova-accent/[0.02]'
                      }`}
                    >
                      {/* Active indicator */}
                      {isActive && (
                        <div className="absolute left-2 top-1/2 -translate-y-1/2 w-1.5 h-1.5 rounded-full bg-nova-accent animate-pulse" />
                      )}
                      {/* Completed check */}
                      {isPast && (
                        <div className="absolute left-2 top-1/2 -translate-y-1/2 text-nova-success text-xs">✓</div>
                      )}
                      {step}
                    </div>
                    {i < NOVA_STEPS.length - 1 && (
                      <div className="relative my-1">
                        <span className={`text-lg select-none transition-colors duration-300 ${
                          isPast ? 'text-nova-accent' : 'text-nova-accent/30'
                        }`}>↓</span>
                        {/* Connecting line glow */}
                        {isPast && (
                          <div className="absolute inset-0 flex items-center justify-center pointer-events-none">
                            <div className="w-px h-full bg-nova-accent/40 shadow-[0_0_6px_rgba(139,92,246,0.5)]" />
                          </div>
                        )}
                      </div>
                    )}
                  </React.Fragment>
                );
              })}
            </div>
          </div>
        </div>

        {/* Below paragraph */}
        <p className="text-nova-textSecondary text-base md:text-lg leading-relaxed max-w-3xl mx-auto text-center">
          Complex work often requires research, tools, files, code, analysis,
          verification, and multiple steps. AEVRIX is designed to coordinate those
          capabilities around a single objective.
        </p>
      </div>
    </section>
  );
}
