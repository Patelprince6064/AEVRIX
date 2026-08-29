import React, { useState, useEffect, useRef } from 'react';
import { HOW_IT_WORKS_STEPS } from '../../data/novaContent';

export default function HowItWorks() {
  const [activeStep, setActiveStep] = useState(0);
  const [visibleSteps, setVisibleSteps] = useState(new Set());
  const sectionRef = useRef(null);
  const hasAnimated = useRef(false);

  // Auto-cycle through steps
  useEffect(() => {
    const interval = setInterval(() => {
      setActiveStep((prev) => (prev + 1) % HOW_IT_WORKS_STEPS.length);
    }, 2500);
    return () => clearInterval(interval);
  }, []);

  // Animate steps on scroll into view
  useEffect(() => {
    const observer = new IntersectionObserver(
      (entries) => {
        entries.forEach((entry) => {
          if (entry.isIntersecting && !hasAnimated.current) {
            hasAnimated.current = true;
            // Stagger reveal all steps
            HOW_IT_WORKS_STEPS.forEach((_, i) => {
              setTimeout(() => {
                setVisibleSteps(prev => new Set([...prev, i]));
              }, i * 150);
            });
          }
        });
      },
      { threshold: 0.2 }
    );

    if (sectionRef.current) {
      observer.observe(sectionRef.current);
    }

    return () => observer.disconnect();
  }, []);

  return (
    <section id="how-it-works" ref={sectionRef} className="py-24 section-reveal">
      <div className="max-w-3xl mx-auto px-6">
        <h2 className="font-display text-3xl md:text-4xl text-center text-white font-semibold mb-16">
          From Intent to Execution
        </h2>

        <div className="relative">
          {/* Vertical connecting line with animated progress */}
          <div className="absolute left-[19px] top-0 bottom-0 w-px bg-nova-border hidden md:block">
            <div
              className="absolute top-0 left-0 w-full bg-gradient-to-b from-nova-accent to-nova-accentDeep transition-all duration-700 ease-out"
              style={{
                height: `${((activeStep + 1) / HOW_IT_WORKS_STEPS.length) * 100}%`,
                boxShadow: '0 0 10px rgba(139, 92, 246, 0.5)',
              }}
            />
          </div>

          <div className="space-y-4">
            {HOW_IT_WORKS_STEPS.map((step, index) => {
              const isActive = index === activeStep;
              const isVisible = visibleSteps.has(index);
              const isPast = index < activeStep;

              return (
                <div
                  key={step.number}
                  className={`relative flex items-start gap-6 transition-all duration-500 ${
                    isVisible
                      ? 'opacity-100 translate-x-0'
                      : 'opacity-0 -translate-x-4'
                  }`}
                  style={{ transitionDelay: `${index * 50}ms` }}
                >
                  {/* Timeline dot */}
                  <div className="relative z-10 shrink-0 hidden md:flex items-center justify-center w-10 h-10">
                    <div
                      className={`w-3 h-3 rounded-full transition-all duration-500 ${
                        isActive
                          ? 'bg-nova-accent shadow-[0_0_16px_rgba(139,92,246,0.7)] scale-125'
                          : isPast
                          ? 'bg-nova-accent/60 shadow-[0_0_8px_rgba(139,92,246,0.3)]'
                          : 'bg-nova-border'
                      }`}
                    />
                    {isActive && (
                      <div className="absolute w-6 h-6 rounded-full border border-nova-accent/40 animate-ping" />
                    )}
                  </div>

                  {/* Step card */}
                  <div
                    className={`nova-card p-6 rounded-xl flex-1 transition-all duration-500 border ${
                      isActive
                        ? 'border-nova-accent/40 bg-nova-accent/[0.06] shadow-[0_0_30px_rgba(139,92,246,0.1)]'
                        : isPast
                        ? 'border-nova-accent/20 bg-white/[0.02]'
                        : 'border-white/[0.06]'
                    }`}
                  >
                    <div className="flex items-center gap-4 mb-2">
                      <span className={`font-mono text-lg font-bold transition-colors duration-500 ${
                        isActive ? 'text-nova-accent' : isPast ? 'text-nova-accent/50' : 'text-nova-textMuted'
                      }`}>
                        {step.number}
                      </span>
                      <h3
                        className={`font-display text-sm uppercase tracking-[0.2em] transition-colors duration-500 ${
                          isActive ? 'text-white' : isPast ? 'text-nova-textSecondary' : 'text-nova-textMuted'
                        }`}
                      >
                        {step.title}
                      </h3>
                      {isActive && (
                        <span className="ml-auto flex gap-1">
                          <span className="w-1.5 h-1.5 rounded-full bg-nova-accent animate-pulse" />
                          <span className="w-1.5 h-1.5 rounded-full bg-nova-accent animate-pulse" style={{ animationDelay: '0.2s' }} />
                          <span className="w-1.5 h-1.5 rounded-full bg-nova-accent animate-pulse" style={{ animationDelay: '0.4s' }} />
                        </span>
                      )}
                      {isPast && (
                        <span className="ml-auto text-nova-success text-xs font-mono">✓</span>
                      )}
                    </div>
                    <p
                      className={`text-sm leading-relaxed transition-colors duration-500 ${
                        isActive ? 'text-nova-text' : isPast ? 'text-nova-textSecondary' : 'text-nova-textMuted'
                      }`}
                    >
                      {step.description}
                    </p>
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      </div>
    </section>
  );
}
