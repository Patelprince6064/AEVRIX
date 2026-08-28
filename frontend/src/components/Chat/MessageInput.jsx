import React, { useState, useRef, useEffect } from 'react';
import { CornerDownLeft, Square, Paperclip, Loader2, X } from 'lucide-react';
import FileCard from '../Files/FileCard';

const API_BASE = '/api';

export function MessageInput({
  onSendMessage,
  onStopStreaming,
  isStreaming,
  disabled,
  conversationId,
}) {
  const [text, setText] = useState('');
  const [attachedFiles, setAttachedFiles] = useState([]);
  const [isUploading, setIsUploading] = useState(false);
  const textareaRef = useRef(null);
  const fileInputRef = useRef(null);

  useEffect(() => {
    if (textareaRef.current) {
      textareaRef.current.style.height = 'auto';
      textareaRef.current.style.height = `${Math.min(
        textareaRef.current.scrollHeight,
        200
      )}px`;
    }
  }, [text]);

  const handleFileUpload = async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;

    setIsUploading(true);
    const formData = new FormData();
    formData.append('file', file);
    if (conversationId) {
      formData.append('conversation_id', conversationId);
    }

    try {
      const token = localStorage.getItem('nova_token');
      const headers = {};
      if (token) headers['Authorization'] = `Bearer ${token}`;

      const res = await fetch(`${API_BASE}/files/upload`, {
        method: 'POST',
        headers,
        body: formData,
      });
      if (!res.ok) throw new Error('Upload failed');
      const data = await res.json();
      setAttachedFiles((prev) => [...prev, data]);
    } catch (err) {
      console.error('Upload error:', err);
    } finally {
      setIsUploading(false);
      if (fileInputRef.current) fileInputRef.current.value = '';
    }
  };

  const removeFile = (id) => {
    setAttachedFiles((prev) => prev.filter((f) => f.id !== id));
  };

  const handleSubmit = (e) => {
    e?.preventDefault();
    if ((!text.trim() && attachedFiles.length === 0) || isStreaming || disabled) return;

    let finalPrompt = text.trim();
    if (attachedFiles.length > 0) {
      const fileNames = attachedFiles.map((f) => f.original_filename || f.filename).join(', ');
      finalPrompt = finalPrompt ? `${finalPrompt} (Attached files: ${fileNames})` : `Please inspect and analyze the attached file: ${fileNames}`;
    }

    onSendMessage(finalPrompt);
    setText('');
    setAttachedFiles([]);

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
        {/* Attached Files Bar */}
        {attachedFiles.length > 0 && (
          <div className="flex flex-wrap gap-2 mb-2 p-2 rounded-lg bg-zinc-900/90 border border-zinc-800">
            {attachedFiles.map((file) => (
              <FileCard
                key={file.id}
                file={file}
                onDelete={removeFile}
                isCompact={true}
              />
            ))}
          </div>
        )}

        <form
          onSubmit={handleSubmit}
          className="relative flex items-end gap-3 p-3 bg-[#050505] border border-white/[0.16] focus-within:border-white transition-colors"
        >
          {/* File Upload Input & Paperclip Button */}
          <input
            ref={fileInputRef}
            type="file"
            className="hidden"
            onChange={handleFileUpload}
            accept=".csv,.tsv,.json,.pdf,.docx,.xlsx,.txt,.md"
          />

          <button
            type="button"
            onClick={() => fileInputRef.current?.click()}
            disabled={disabled || isUploading}
            className="pb-2 pl-0.5 text-gray-400 hover:text-white transition-colors disabled:opacity-30"
            title="Attach file (CSV, PDF, DOCX, XLSX, JSON, TXT)"
          >
            {isUploading ? (
              <Loader2 className="w-4 h-4 animate-spin text-indigo-400" />
            ) : (
              <Paperclip className="w-4 h-4" />
            )}
          </button>

          {/* Prompt Identifier */}
          <div className="pb-2.5 select-none font-mono text-xs font-bold text-gray-400">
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
                : 'Enter query, file instruction, or attach a dataset...'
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
                disabled={(!text.trim() && attachedFiles.length === 0) || disabled}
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
            <span className="uppercase tracking-wider">FILES & PYTHON SANDBOX ACTIVE</span>
          </div>
          <span className="hidden sm:inline uppercase tracking-widest text-gray-600">ENTER ↵ SEND • SHIFT+ENTER ↵ NEWLINE</span>
        </div>
      </div>
    </div>
  );
}
