import React, { useState, useRef, useEffect } from 'react';
import { CornerDownLeft, Square } from 'lucide-react';

export function MessageInput({
  onSendMessage,
  onStopStreaming,
  isStreaming,
  disabled,
}) {
  const [text, setText] = useState('');
  const textareaRef = useRef(null);

  useEffect(() => {
    if (textareaRef.current) {
      textareaRef.current.style.height = 'auto';
      textareaRef.current.style.height = `${Math.min(
        textareaRef.current.scrollHeight,
        200
      )}px`;
    }
  }, [text]);

  const handleSubmit = (e) => {
    e?.preventDefault();
    if (!text.trim() || isStreaming || disabled) return;

    onSendMessage(text);
    setText('');

    if (textareaRef.current) {
      textareaRef.current.style.height = 'auto';
    }
  };

  const handleKeyDown = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSubmit();
    }
  };

  return (
    <div className="p-4 md:px-12 pb-6 bg-black border-t border-white/[0.12]">
      <div className="max-w-4xl mx-auto">
        <form
          onSubmit={handleSubmit}
          className="relative flex items-end gap-3 p-3 bg-[#050505] border border-white/[0.16] focus-within:border-white transition-colors"
        >
          {/* Prompt Identifier */}
          <div className="pb-2.5 pl-1 select-none font-mono text-xs font-bold text-gray-400">
            NOVA&nbsp;&gt;
          </div>

          <textarea
            ref={textareaRef}
            rows={1}
            value={text}
            onChange={(e) => setText(e.target.value)}
            onKeyDown={handleKeyDown}
            disabled={disabled}
            placeholder={
              isStreaming
                ? 'Synthesizing output...'
                : 'Enter query or instruction...'
            }
            className="flex-1 max-h-48 min-h-[38px] py-1.5 bg-transparent font-mono text-xs md:text-sm text-white placeholder:text-gray-600 resize-none focus:outline-none leading-relaxed"
          />

          <div className="pb-1">
            {isStreaming ? (
              <button
                type="button"
                onClick={onStopStreaming}
                className="px-3 py-1.5 bg-red-600 hover:bg-red-500 text-white font-mono text-xs uppercase tracking-wider font-bold transition-all flex items-center gap-1.5"
                title="Halt stream"
              >
                <Square className="w-3 h-3 fill-white" />
                <span>HALT</span>
              </button>
            ) : (
              <button
                type="submit"
                disabled={!text.trim() || disabled}
                className="px-3.5 py-1.5 bg-white text-black hover:bg-[#E5E5E5] disabled:opacity-20 disabled:hover:bg-white font-mono text-xs uppercase tracking-wider font-bold transition-all flex items-center gap-1.5"
                title="Execute prompt"
              >
                <span>EXEC</span>
                <CornerDownLeft className="w-3.5 h-3.5 stroke-[2.5]" />
              </button>
            )}
          </div>
        </form>

        {/* Technical Keybindings & Status */}
        <div className="flex items-center justify-between font-mono text-[10px] text-gray-500 pt-2 px-1">
          <div className="flex items-center gap-2">
            <span className="uppercase tracking-wider text-gray-400">STATUS: READY</span>
            <span>•</span>
            <span className="uppercase tracking-wider">MODULAR AGENT CORE</span>
          </div>
          <span className="hidden sm:inline uppercase tracking-widest text-gray-600">ENTER ↵ SEND • SHIFT+ENTER ↵ NEWLINE</span>
        </div>
      </div>
    </div>
  );
}
