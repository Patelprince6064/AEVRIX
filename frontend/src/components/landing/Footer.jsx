import React from 'react';
import { Link } from 'react-router-dom';

const PRODUCT_LINKS = [
  { label: 'Features', href: '#features' },
  { label: 'Capabilities', href: '#capabilities' },
  { label: 'Architecture', href: '#architecture' },
  { label: 'Roadmap', href: '#roadmap' },
];

const RESOURCE_LINKS = [
  { label: 'Documentation', href: '/docs' },
  { label: 'GitHub', href: '#' },
  { label: 'API', href: '#' },
];

const SECURITY_LINKS = [
  { label: 'Privacy', href: '#' },
  { label: 'Terms', href: '#' },
];

export default function Footer() {
  const handleAnchorClick = (e, href) => {
    if (href.startsWith('#')) {
      e.preventDefault();
      const target = document.querySelector(href);
      if (target) {
        target.scrollIntoView({ behavior: 'smooth', block: 'start' });
      }
    }
  };

  return (
    <footer className="bg-nova-surface border-t border-nova-border py-16">
      <div className="max-w-6xl mx-auto px-6">
        <div className="grid grid-cols-1 md:grid-cols-4 gap-12 mb-12">
          {/* Brand */}
          <div>
            <Link to="/" className="flex items-center gap-2 mb-3">
              <img src="/logo.png?v=2" alt="AEVRIX Logo" className="w-8 h-8" />
              <span className="font-display text-xl font-semibold text-nova-text tracking-tight">AEVRIX</span>
            </Link>
            <p className="text-nova-textSecondary text-sm leading-relaxed">
              Autonomous AI Agent Platform
            </p>
          </div>

          {/* Product */}
          <div>
            <h4 className="text-nova-text font-semibold text-sm mb-4">Product</h4>
            <ul className="space-y-2.5">
              {PRODUCT_LINKS.map((link) => (
                <li key={link.label}>
                  <a
                    href={link.href}
                    onClick={(e) => handleAnchorClick(e, link.href)}
                    className="text-sm text-nova-textSecondary hover:text-nova-text transition-colors duration-200"
                  >
                    {link.label}
                  </a>
                </li>
              ))}
            </ul>
          </div>

          {/* Resources */}
          <div>
            <h4 className="text-nova-text font-semibold text-sm mb-4">Resources</h4>
            <ul className="space-y-2.5">
              {RESOURCE_LINKS.map((link) => (
                <li key={link.label}>
                  {link.href.startsWith('#') ? (
                    <a
                      href={link.href}
                      onClick={(e) => handleAnchorClick(e, link.href)}
                      className="text-sm text-nova-textSecondary hover:text-nova-text transition-colors duration-200"
                    >
                      {link.label}
                    </a>
                  ) : (
                    <Link
                      to={link.href}
                      className="text-sm text-nova-textSecondary hover:text-nova-text transition-colors duration-200"
                    >
                      {link.label}
                    </Link>
                  )}
                </li>
              ))}
            </ul>
          </div>

          {/* Security */}
          <div>
            <h4 className="text-nova-text font-semibold text-sm mb-4">Security</h4>
            <ul className="space-y-2.5">
              {SECURITY_LINKS.map((link) => (
                <li key={link.label}>
                  <a
                    href={link.href}
                    className="text-sm text-nova-textSecondary hover:text-nova-text transition-colors duration-200"
                  >
                    {link.label}
                  </a>
                </li>
              ))}
            </ul>
          </div>
        </div>

        {/* Bottom */}
        <div className="pt-8 border-t border-nova-border flex flex-col md:flex-row items-center justify-between gap-4">
          <span className="font-mono text-xs text-nova-textSecondary">
            © 2026 AEVRIX
          </span>
          <span className="text-xs text-nova-textSecondary">
            Built for the next generation of AI.
          </span>
        </div>
      </div>
    </footer>
  );
}
