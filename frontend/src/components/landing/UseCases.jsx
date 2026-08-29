import React from 'react';
import { USE_CASES } from '../../data/novaContent';

export default function UseCases() {
  return (
    <section id="use-cases" className="py-24 section-reveal">
      <div className="max-w-6xl mx-auto px-6">
        <h2 className="font-display text-3xl md:text-4xl text-center text-white font-semibold mb-16">
          Built for Real Work
        </h2>

        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {USE_CASES.map((useCase, index) => (
            <div
              key={index}
              className="nova-card rounded-xl p-8 border border-white/[0.06] transition-all duration-300 hover:border-nova-accent/40 hover:shadow-[0_0_30px_rgba(124,58,237,0.15)] group"
            >
              <h3 className="font-display text-white font-semibold text-lg mb-3">
                {useCase.title}
              </h3>
              <p className="text-nova-accent italic text-sm mb-6">
                "{useCase.prompt}"
              </p>
              <div className="flex items-center flex-wrap gap-2">
                {useCase.flow.map((step, i) => (
                  <React.Fragment key={i}>
                    <span className="nova-card rounded-full px-3 py-1 text-xs text-nova-textSecondary border border-white/[0.06]">
                      {step}
                    </span>
                    {i < useCase.flow.length - 1 && (
                      <span className="text-nova-textSecondary/40 text-xs">→</span>
                    )}
                  </React.Fragment>
                ))}
              </div>
            </div>
          ))}
        </div>
      </div>
    </section>
  );
}
