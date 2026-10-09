import React, { useState, useEffect } from 'react';
import { X, Table, FileText, Download, Loader2 } from 'lucide-react';
import { API_BASE } from '../../services/api';

export default function FilePreview({ file, onClose }) {
  const [loading, setLoading] = useState(true);
  const [previewData, setPreviewData] = useState(null);
  const [error, setError] = useState(null);

  useEffect(() => {
    if (!file) return;
    setLoading(true);
    setError(null);

    const token = localStorage.getItem('nova_token');
    const headers = { 'Content-Type': 'application/json' };
    if (token) headers['Authorization'] = `Bearer ${token}`;

    fetch(`${API_BASE}/files/${file.id}/preview`, { headers })
      .then((res) => {
        if (!res.ok) throw new Error('Failed to load preview');
        return res.json();
      })
      .then((data) => {
        setPreviewData(data);
      })
      .catch((err) => {
        setError(err.message || 'Failed to load preview');
      })
      .finally(() => {
        setLoading(false);
      });
  }, [file]);

  if (!file) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/70 backdrop-blur-sm animate-in fade-in duration-200">
      <div className="bg-zinc-900 border border-zinc-800 rounded-2xl w-full max-w-4xl max-h-[85vh] flex flex-col shadow-2xl overflow-hidden">
        {/* Header */}
        <div className="flex items-center justify-between px-6 py-4 border-b border-zinc-800 bg-zinc-900/80">
          <div className="flex items-center gap-3">
            <div className="p-2 rounded-lg bg-zinc-800 border border-zinc-700">
              <FileText className="w-5 h-5 text-indigo-400" />
            </div>
            <div>
              <h3 className="text-base font-semibold text-zinc-100 font-mono">
                {file.original_filename || file.filename}
              </h3>
              <p className="text-xs text-zinc-400 font-mono">
                {file.file_type?.toUpperCase()} • {previewData?.total_rows ? `${previewData.total_rows} rows` : ''}{' '}
                {previewData?.total_pages ? `${previewData.total_pages} pages` : ''}
              </p>
            </div>
          </div>

          <div className="flex items-center gap-2">
            <a
              href={`${API_BASE}/files/${file.id}/download`}
              target="_blank"
              rel="noopener noreferrer"
              className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-zinc-800 hover:bg-zinc-700 text-xs font-mono text-zinc-200 transition-colors"
            >
              <Download className="w-3.5 h-3.5" />
              Download
            </a>
            <button
              onClick={onClose}
              className="p-1.5 rounded-lg hover:bg-zinc-800 text-zinc-400 hover:text-zinc-100 transition-colors"
            >
              <X className="w-5 h-5" />
            </button>
          </div>
        </div>

        {/* Content Body */}
        <div className="p-6 overflow-y-auto flex-1 font-mono text-xs text-zinc-300">
          {loading && (
            <div className="flex items-center justify-center py-16 text-zinc-400 gap-2">
              <Loader2 className="w-5 h-5 animate-spin text-indigo-400" />
              <span>Loading document preview...</span>
            </div>
          )}

          {error && (
            <div className="p-4 rounded-xl bg-red-500/10 border border-red-500/20 text-red-400">
              {error}
            </div>
          )}

          {!loading && !error && previewData && (
            <div className="whitespace-pre-wrap bg-zinc-950 p-4 rounded-xl border border-zinc-800/80 leading-relaxed font-mono">
              {previewData.data}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
