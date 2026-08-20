import React, { useEffect } from 'react';
import { X } from 'lucide-react';

export function Modal({ isOpen, onClose, title, children, footer }) {
  useEffect(() => {
    const handleKeyDown = (e) => {
      if (e.key === 'Escape' && isOpen) {
        onClose();
      }
    };
    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [isOpen, onClose]);

  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/60 backdrop-blur-sm animate-fade-in">
      <div
        className="w-full max-w-md bg-nova-surface border border-nova-border rounded-xl shadow-2xl overflow-hidden"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex items-center justify-between px-5 py-4 border-b border-nova-border">
          <h3 className="font-semibold text-nova-text text-base">{title}</h3>
          <button
            onClick={onClose}
            className="p-1 rounded-lg text-nova-textMuted hover:text-nova-text hover:bg-nova-card transition-colors"
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        <div className="px-5 py-4 text-sm text-nova-textMuted">{children}</div>

        {footer && <div className="flex justify-end gap-2 px-5 py-3.5 bg-nova-bg/50 border-t border-nova-border">{footer}</div>}
      </div>
    </div>
  );
}
