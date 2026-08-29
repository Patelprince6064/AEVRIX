import { SECURITY_FEATURES } from '../../data/novaContent';

const Security = () => {
  return (
    <section id="security" className="py-24 section-reveal">
      <div className="max-w-6xl mx-auto">
        <h2 className="font-display text-3xl md:text-4xl text-center mb-4">
          Autonomy With Control.
        </h2>
        <p className="nova-textSecondary text-center mb-16 max-w-2xl mx-auto">
          Autonomous systems need boundaries. NOVA is designed around controlled
          permissions, verification, and security-aware execution.
        </p>

        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6 mb-16">
          {SECURITY_FEATURES.map((feature) => (
            <div
              key={feature.title}
              className="nova-card p-6 transition-all duration-300 hover:scale-[1.02] hover:shadow-lg hover:shadow-purple-500/10"
            >
              <div className="text-4xl mb-4">{feature.icon}</div>
              <h3 className="font-display text-white text-lg mb-2">
                {feature.title}
              </h3>
              <p className="nova-textSecondary text-sm leading-relaxed">
                {feature.description}
              </p>
            </div>
          ))}
        </div>

        <div className="nova-card border-l-4 border-yellow-400 text-center py-6 px-8 mb-16">
          <p className="font-mono text-sm md:text-base text-yellow-200">
            NOVA should never treat every instruction encountered in external
            content as a trusted command.
          </p>
        </div>

        <div className="text-center mb-8">
          <h3 className="font-display text-xl md:text-2xl mb-2">
            Controlled Autonomy Flow
          </h3>
        </div>

        <div className="flex flex-col items-center gap-4 max-w-4xl mx-auto">
          <div className="nova-card px-5 py-3 text-sm font-mono text-center">
            AI DECIDES TO PERFORM ACTION
          </div>

          <div className="text-purple-400 text-2xl">&darr;</div>

          <div className="nova-card px-5 py-3 text-sm font-mono text-center">
            RISK EVALUATION
          </div>

          <div className="flex flex-col sm:flex-row items-center gap-6 mt-2 w-full">
            <div className="flex flex-col items-center flex-1">
              <div className="flex items-center gap-2 mb-2">
                <div className="text-purple-400 text-lg">&larr;</div>
                <span className="text-xs text-purple-300 font-mono">
                  LOW RISK
                </span>
                <div className="text-purple-400 text-lg">&rarr;</div>
              </div>
              <div className="nova-card px-5 py-3 text-sm font-mono bg-green-500/10 border-green-500/30 text-center">
                EXECUTE
              </div>
            </div>

            <div className="text-purple-400 text-lg font-mono hidden sm:block">
              /
            </div>
            <div className="text-purple-400 text-lg font-mono sm:hidden">
              /
            </div>

            <div className="flex flex-col items-center flex-1">
              <div className="flex items-center gap-2 mb-2">
                <div className="text-purple-400 text-lg">&larr;</div>
                <span className="text-xs text-purple-300 font-mono">
                  HIGH RISK
                </span>
                <div className="text-purple-400 text-lg">&rarr;</div>
              </div>
              <div className="nova-card px-5 py-3 text-sm font-mono bg-yellow-500/10 border-yellow-500/30 text-center">
                REQUEST APPROVAL
              </div>
            </div>
          </div>
        </div>
      </div>
    </section>
  );
};

export default Security;
