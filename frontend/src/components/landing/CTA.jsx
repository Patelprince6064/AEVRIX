import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';

const PIPELINE_STEPS = ['UNDERSTAND', 'PLAN', 'ACT', 'VERIFY', 'COMPLETE'];

export default function CTA() {
  const [activeStep, setActiveStep] = useState(0);

  useEffect(() => {
    const interval = setInterval(() => {
      setActiveStep(prev => (prev + 1) % PIPELINE_STEPS.length);
    }, 1500);
    return () => clearInterval(interval);
  }, []);

  return (
    <section className="relative py-32 overflow-hidden section-reveal">
      {/* Animated glow background */}
      <div className="absolute inset-0 pointer-events-none">
        <div className="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 w-[800px] h-[800px] bg-nova-radial-glow opacity-30 blur-3xl animate-pulse-slow" />
      </div>

      {/* Floating particles */}
      <div className="absolute inset-0 pointer-events-none overflow-hidden">
        {[...Array(8)].map((_, i) => (
          <div
            key={i}
            className="absolute w-1 h-1 rounded-full bg-nova-accent/20 float-particle"
            style={{
              left: `${10 + i * 12}%`,
              top: `${15 + (i % 4) * 20}%`,
              animationDelay: `${i * 1.2}s`,
              animationDuration: `${6 + i}s`,
            }}
          />
        ))}
      </div>

      <div className="relative z-10 max-w-4xl mx-auto px-6 text-center">
        {/* Main headline */}
        <h2 className="font-display font-bold text-4xl md:text-5xl lg:text-6xl text-white mb-6">
          Give AEVRIX a Goal.
        </h2>

        {/* Subheading */}
        <p className="text-nova-textSecondary text-lg md:text-xl max-w-2xl mx-auto mb-12">
          Let the agent figure out the work.
        </p>

        {/* CTA Buttons */}
        <div className="flex flex-col sm:flex-row items-center justify-center gap-4 mb-16">
          <Link
            to="/agent"
            className="btn-nova-primary inline-flex items-center gap-2 px-8 py-4 text-base font-semibold bg-nova-accent text-white rounded-xl group"
          >
            Launch AEVRIX
            <span className="text-lg transition-transform duration-300 group-hover:translate-x-1">→</span>
          </Link>
          <a
            href="#architecture"
            className="inline-flex items-center gap-2 px-8 py-4 text-base font-semibold border border-nova-border hover:border-nova-accent/40 text-nova-textSecondary hover:text-nova-text rounded-xl transition-all duration-300 hover:bg-white/[0.03]"
          >
            Explore Architecture
          </a>
        </div>

        {/* Pipeline flow with animated indicator */}
        <div className="relative inline-flex items-center justify-center flex-wrap gap-3 p-4 rounded-2xl bg-white/[0.02] border border-white/[0.04]">
          {PIPELINE_STEPS.map((step, i) => (
            <React.Fragment key={step}>
              <span
                className={`px-4 py-2 rounded-lg text-xs font-mono tracking-wider transition-all duration-400 relative ${
                  i === activeStep
                    ? 'text-nova-accent bg-nova-accent/10 border border-nova-accent/30 shadow-[0_0_15px_rgba(139,92,246,0.2)]'
                    : i < activeStep
                    ? 'text-nova-success bg-nova-success/5 border border-nova-success/20'
                    : 'text-nova-textSecondary border border-nova-border/50 bg-white/[0.03]'
                }`}
              >
                {i < activeStep && <span className="mr-1.5">✓</span>}
                {i === activeStep && <span className="mr-1.5 animate-pulse">●</span>}
                {step}
              </span>
              {i < PIPELINE_STEPS.length - 1 && (
                <span className={`text-sm select-none transition-colors duration-300 ${
                  i < activeStep ? 'text-nova-success' : 'text-nova-accent/40'
                }`}>→</span>
              )}
            </React.Fragment>
          ))}

          {/* Active step glow line */}
          <div
            className="absolute bottom-0 h-0.5 bg-gradient-to-r from-transparent via-nova-accent to-transparent transition-all duration-500 ease-out"
            style={{
              left: `${(activeStep / PIPELINE_STEPS.length) * 100}%`,
              width: `${100 / PIPELINE_STEPS.length}%`,
              boxShadow: '0 0 10px rgba(139, 92, 246, 0.5)',
            }}
          />
        </div>
      </div>
    </section>
  );
}
