export default function Memory() {
  const steps = [
    { icon: "💬", label: "Conversation" },
    { icon: "🧠", label: "Relevant Memory" },
    { icon: "🔗", label: "Context" },
    { icon: "⚡", label: "Better Future Tasks" },
  ];

  return (
    <section className="py-24 section-reveal">
      <div className="max-w-3xl mx-auto px-6">
        <h2 className="font-display text-3xl md:text-4xl text-center text-nova-text mb-16">
          Context That Carries Forward
        </h2>

        {/* Desktop flow */}
        <div className="hidden md:flex items-center justify-center gap-4 mb-12">
          {steps.map((step, i) => (
            <div key={step.label} className="flex items-center gap-4">
              <div className="nova-card rounded-lg px-6 py-4 flex flex-col items-center gap-2 min-w-[130px]">
                <span className="text-xl">{step.icon}</span>
                <span className="font-mono text-sm text-nova-text text-center">
                  {step.label}
                </span>
              </div>
              {i < steps.length - 1 && (
                <span className="text-nova-accent text-xl font-mono">→</span>
              )}
            </div>
          ))}
        </div>

        {/* Mobile flow */}
        <div className="flex md:hidden flex-col items-center gap-3 mb-12">
          {steps.map((step, i) => (
            <div key={step.label} className="flex flex-col items-center gap-3">
              <div className="nova-card rounded-lg px-6 py-4 flex items-center gap-3 w-full max-w-[240px]">
                <span className="text-xl">{step.icon}</span>
                <span className="font-mono text-sm text-nova-text">
                  {step.label}
                </span>
              </div>
              {i < steps.length - 1 && (
                <span className="text-nova-accent text-xl font-mono">→</span>
              )}
            </div>
          ))}
        </div>

        <p className="text-nova-textSecondary text-center text-base leading-relaxed mb-12">
          AEVRIX can use relevant context to make future interactions more useful
          while maintaining controlled access to user information.
        </p>

        <div className="nova-card rounded-lg border border-nova-border px-6 py-4 text-center">
          <p className="text-nova-textMuted text-sm">
            🔒 Memory isolation ensures user data remains controlled and secure.
          </p>
        </div>
      </div>
    </section>
  );
}
