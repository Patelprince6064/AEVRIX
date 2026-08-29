import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import { Menu, X } from 'lucide-react';
import { NAV_LINKS } from '../../data/novaContent';

export default function Navbar() {
  const [scrolled, setScrolled] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);

  useEffect(() => {
    const handleScroll = () => setScrolled(window.scrollY > 20);
    window.addEventListener('scroll', handleScroll, { passive: true });
    return () => window.removeEventListener('scroll', handleScroll);
  }, []);

  const handleNavClick = (e, href) => {
    e.preventDefault();
    setMobileOpen(false);
    const target = document.querySelector(href);
    if (target) {
      target.scrollIntoView({ behavior: 'smooth', block: 'start' });
    }
  };

  return (
    <nav
      className={`fixed top-0 left-0 w-full z-50 transition-all duration-500 ease-out ${
        scrolled
          ? 'bg-nova-surface/80 backdrop-blur-xl border-b border-nova-border shadow-lg shadow-black/20'
          : 'bg-transparent'
      }`}
    >
      <div className="max-w-7xl mx-auto px-6 h-16 flex items-center justify-between">
        {/* Logo */}
        <a href="#" className="font-display text-xl font-semibold text-nova-text tracking-tight flex items-center gap-1.5 group">
          <span className="text-nova-accent logo-pulse transition-all duration-300 group-hover:scale-110 group-hover:text-nova-accentDeep">✦</span>
          <span className="transition-colors duration-300 group-hover:text-white">AEVRIX</span>
        </a>

        {/* Desktop Navigation */}
        <div className="hidden md:flex items-center gap-1">
          {NAV_LINKS.map((link) => (
            <a
              key={link.href}
              href={link.href}
              onClick={(e) => handleNavClick(e, link.href)}
              className="relative px-3 py-2 text-sm text-nova-textSecondary hover:text-nova-accent transition-colors duration-200 rounded-lg hover:bg-white/[0.04] group"
            >
              <span className="relative z-10">{link.label}</span>
              <span className="absolute bottom-1 left-3 right-3 h-px bg-nova-accent scale-x-0 group-hover:scale-x-100 transition-transform duration-300 origin-left" />
            </a>
          ))}
        </div>

        {/* CTA Button */}
        <div className="hidden md:block">
          <Link
            to="/agent"
            className="btn-nova-primary inline-flex items-center gap-2 px-5 py-2 text-sm font-medium bg-nova-accent text-white rounded-lg"
          >
            Launch AEVRIX
            <span className="text-white/70 transition-transform duration-300 group-hover:translate-x-1">→</span>
          </Link>
        </div>

        {/* Mobile Hamburger */}
        <button
          onClick={() => setMobileOpen(!mobileOpen)}
          className="md:hidden p-2 text-nova-textSecondary hover:text-nova-text transition-colors rounded-lg hover:bg-white/[0.05]"
          aria-label={mobileOpen ? 'Close menu' : 'Open menu'}
        >
          <div className="relative w-5 h-5">
            <Menu className={`absolute inset-0 transition-all duration-300 ${mobileOpen ? 'opacity-0 rotate-90' : 'opacity-100 rotate-0'}`} />
            <X className={`absolute inset-0 transition-all duration-300 ${mobileOpen ? 'opacity-100 rotate-0' : 'opacity-0 -rotate-90'}`} />
          </div>
        </button>
      </div>

      {/* Mobile Menu */}
      <div
        className={`md:hidden overflow-hidden transition-all duration-400 ease-out ${
          mobileOpen ? 'max-h-96 opacity-100' : 'max-h-0 opacity-0'
        }`}
      >
        <div className="nova-glass border-t border-nova-border">
          <div className="px-6 py-4 flex flex-col gap-1">
            {NAV_LINKS.map((link, i) => (
              <a
                key={link.href}
                href={link.href}
                onClick={(e) => handleNavClick(e, link.href)}
                className="px-3 py-2.5 text-sm text-nova-textSecondary hover:text-nova-accent transition-all duration-200 rounded-lg hover:bg-white/[0.04] translate-x-0 hover:translate-x-1"
                style={{
                  transitionDelay: mobileOpen ? `${i * 50}ms` : '0ms',
                }}
              >
                {link.label}
              </a>
            ))}
            <div className="mt-3 pt-3 border-t border-nova-border">
              <Link
                to="/agent"
                onClick={() => setMobileOpen(false)}
                className="btn-nova-primary flex items-center justify-center gap-2 w-full px-5 py-2.5 text-sm font-medium bg-nova-accent text-white rounded-lg"
              >
                Launch AEVRIX <span className="text-white/70">→</span>
              </Link>
            </div>
          </div>
        </div>
      </div>
    </nav>
  );
}
