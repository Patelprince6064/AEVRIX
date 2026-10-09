import React, { useState, useRef, useEffect } from 'react';
import { ArrowUp, Square, Paperclip, Loader2 } from 'lucide-react';
import FileCard from '../Files/FileCard';
import { API_BASE } from '../../services/api';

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
    <div className="p-4 md:px-12 pb-5 bg-black border-t border-white/[0.08]">
      <div className="max-w-3xl mx-auto">
        {/* Attached Files */}
        {attachedFiles.length > 0 && (
          <div className="flex flex-wrap gap-2 mb-3 p-2 bg-[#080808] border border-white/[0.08]">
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
          className="relative flex items-end gap-3 p-3 bg-[#080808] border border-white/[0.12] focus-within:border-white/[0.3] transition-colors"
        >
          {/* File Upload */}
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
            className="pb-1.5 text-gray-500 hover:text-white transition-colors disabled:opacity-30"
            title="Attach file"
          >
            {isUploading ? (
              <Loader2 className="w-4 h-4 animate-spin" />
            ) : (
              <Paperclip className="w-4 h-4" />
            )}
          </button>

          <textarea
            ref={textareaRef}
            rows={1}
            value={text}
            onChange={(e) => setText(e.target.value)}
            onKeyDown={handleKeyDown}
            disabled={disabled}
            placeholder={
              isStreaming
                ? 'AEVRIX is working...'
                : 'Give AEVRIX a goal...'
            }
            className="flex-1 max-h-48 min-h-[36px] py-1.5 bg-transparent text-sm text-white placeholder:text-gray-600 resize-none focus:outline-none leading-relaxed"
          />

          <div className="pb-0.5">
            {isStreaming ? (
              <button
                type="button"
                onClick={onStopStreaming}
                className="p-2 text-red-400 hover:text-red-300 transition-colors"
                title="Stop"
              >
                <Square className="w-4 h-4 fill-current" />
              </button>
            ) : (
              <button
                type="submit"
                disabled={(!text.trim() && attachedFiles.length === 0) || disabled}
                className="p-2 bg-white text-black disabled:opacity-15 hover:bg-gray-200 transition-all disabled:hover:bg-white"
                title="Send"
              >
                <ArrowUp className="w-4 h-4 stroke-[2.5]" />
              </button>
            )}
          </div>
        </form>

        {/* Status */}
        <div className="flex items-center justify-between pt-2 px-1">
          <div className="flex items-center gap-2 text-[10px] text-gray-600">
            <span className="w-1.5 h-1.5 bg-emerald-500 rounded-full" />
            <span>AEVRIX Ready</span>
          </div>
          <span className="hidden sm:inline text-[10px] text-gray-600">
            Enter to send · Shift+Enter for newline
          </span>
        </div>
      </div>
    </div>
  );
}
