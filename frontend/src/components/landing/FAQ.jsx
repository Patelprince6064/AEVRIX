import React, { useState } from 'react';
import { FAQ_ITEMS } from '../../data/novaContent';

export default function FAQ() {
  const [openIndex, setOpenIndex] = useState(null);

  const toggle = (index) => {
    setOpenIndex(openIndex === index ? null : index);
  };

  return (
    <section id="faq" className="py-24 section-reveal">
      <div className="max-w-3xl mx-auto px-6">
        <h2 className="font-display text-3xl md:text-4xl text-center text-white font-semibold mb-16">
          Frequently Asked Questions
        </h2>

        <div className="space-y-0">
          {FAQ_ITEMS.map((item, index) => {
            const isOpen = openIndex === index;

            return (
              <div
                key={index}
                className="nova-card border-b border-white/[0.06]"
              >
                <button
                  onClick={() => toggle(index)}
                  className="w-full flex items-center justify-between py-5 text-left cursor-pointer hover:text-nova-accent transition-colors duration-200"
                >
                  <span className="font-display text-white font-medium pr-4">
                    {item.question}
                  </span>
                  <span className="text-nova-textSecondary text-xl flex-shrink-0 transition-transform duration-300">
                    {isOpen ? '−' : '+'}
                  </span>
                </button>

                <div
                  className="overflow-hidden transition-all duration-300 ease-in-out"
                  style={{ maxHeight: isOpen ? '200px' : '0px' }}
                >
                  <p className="text-nova-textSecondary text-sm leading-relaxed pb-5">
                    {item.answer}
                  </p>
                </div>
              </div>
            );
          })}
        </div>
      </div>
    </section>
  );
}
