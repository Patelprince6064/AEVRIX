import React, { useState, useEffect, useCallback } from 'react';
import { FileText, Trash2, RefreshCw, AlertCircle, CheckCircle2, Loader2, X } from 'lucide-react';
import { api } from '../../services/api';

const FILE_TYPE_ICONS = {
  pdf: 'PDF',
  docx: 'DOC',
  txt: 'TXT',
  csv: 'CSV',
  xlsx: 'XLS',
  json: 'JSON',
  md: 'MD',
};

function formatSize(bytes) {
  if (!bytes) return '0 B';
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
}

export default function DocumentPanel({ isOpen, onClose }) {
  const [documents, setDocuments] = useState([]);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState(null);

  const loadDocuments = useCallback(async () => {
    try {
      setIsLoading(true);
      setError(null);
      const data = await api.listFiles();
      setDocuments(data.files || []);
    } catch (err) {
      setError(err.message || 'Failed to load documents.');
    } finally {
      setIsLoading(false);
    }
  }, []);

  useEffect(() => {
    if (isOpen) {
      loadDocuments();
    }
  }, [isOpen, loadDocuments]);

  const handleDelete = async (fileId, filename) => {
    if (!window.confirm(`Delete "${filename}"? This will remove all indexed chunks and embeddings.`)) {
      return;
    }
    try {
      await api.deleteFile(fileId);
      setDocuments((prev) => prev.filter((d) => d.id !== fileId));
    } catch (err) {
      setError(err.message || 'Failed to delete document.');
    }
  };

  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/80 backdrop-blur-sm">
      <div className="w-full max-w-lg mx-4 bg-[#080808] border border-white/[0.12] shadow-2xl max-h-[80vh] flex flex-col">
        {/* Header */}
        <div className="flex items-center justify-between px-5 py-4 border-b border-white/[0.08]">
          <div className="flex items-center gap-2">
            <FileText className="w-4 h-4 text-gray-400" />
            <h2 className="text-sm font-medium text-white">Uploaded Documents</h2>
            <span className="text-[10px] text-gray-600 font-mono">{documents.length}</span>
          </div>
          <div className="flex items-center gap-2">
            <button
              onClick={loadDocuments}
              disabled={isLoading}
              className="p-1.5 text-gray-500 hover:text-white transition-colors"
              title="Refresh"
            >
              <RefreshCw className={`w-3.5 h-3.5 ${isLoading ? 'animate-spin' : ''}`} />
            </button>
            <button
              onClick={onClose}
              className="p-1.5 text-gray-500 hover:text-white transition-colors"
              title="Close"
            >
              <X className="w-4 h-4" />
            </button>
          </div>
        </div>

        {/* Content */}
        <div className="flex-1 overflow-y-auto p-4 space-y-2">
          {error && (
            <div className="p-3 bg-red-500/10 border border-red-500/20 text-xs text-red-400 flex items-center gap-2 mb-3">
              <AlertCircle className="w-3.5 h-3.5 flex-shrink-0" />
              <span>{error}</span>
            </div>
          )}

          {isLoading && documents.length === 0 ? (
            <div className="flex items-center justify-center py-12 text-gray-600 text-xs">
              <Loader2 className="w-4 h-4 animate-spin mr-2" />
              Loading documents...
            </div>
          ) : documents.length === 0 ? (
            <div className="flex flex-col items-center justify-center py-12 text-gray-600 text-xs">
              <FileText className="w-8 h-8 mb-3 text-gray-700" />
              <p>No documents uploaded yet.</p>
              <p className="mt-1 text-gray-700">Upload files in the chat to get started.</p>
            </div>
          ) : (
            documents.map((doc) => (
              <div
                key={doc.id}
                className="flex items-center gap-3 p-3 bg-white/[0.02] border border-white/[0.06] hover:border-white/[0.12] transition-colors group"
              >
                {/* Type Badge */}
                <div className="w-10 h-10 flex items-center justify-center bg-white/[0.04] border border-white/[0.08] text-[10px] font-mono text-gray-500 flex-shrink-0">
                  {FILE_TYPE_ICONS[doc.file_type] || 'FILE'}
                </div>

                {/* Info */}
                <div className="flex-1 min-w-0">
                  <p className="text-xs text-gray-200 truncate font-medium">{doc.original_filename}</p>
                  <div className="flex items-center gap-2 mt-0.5">
                    <span className="text-[10px] text-gray-600">{formatSize(doc.size_bytes)}</span>
                    {doc.meta_info?.page_count && (
                      <span className="text-[10px] text-gray-600">{doc.meta_info.page_count} pages</span>
                    )}
                    {doc.meta_info?.chunk_count > 0 && (
                      <span className="text-[10px] text-gray-600">{doc.meta_info.chunk_count} chunks</span>
                    )}
                  </div>
                </div>

                {/* Status */}
                <div className="flex items-center gap-2 flex-shrink-0">
                  {doc.status === 'deleted' ? (
                    <span className="text-[10px] text-red-500">Deleted</span>
                  ) : doc.meta_info?.indexed ? (
                    <span className="flex items-center gap-1 text-[10px] text-emerald-500">
                      <CheckCircle2 className="w-3 h-3" />
                      Ready
                    </span>
                  ) : (
                    <span className="flex items-center gap-1 text-[10px] text-yellow-500">
                      <Loader2 className="w-3 h-3 animate-spin" />
                      Processing
                    </span>
                  )}

                  <button
                    onClick={() => handleDelete(doc.id, doc.original_filename)}
                    className="opacity-0 group-hover:opacity-100 p-1 text-gray-600 hover:text-red-400 transition-all"
                    title="Delete document"
                  >
                    <Trash2 className="w-3 h-3" />
                  </button>
                </div>
              </div>
            ))
          )}
        </div>

        {/* Footer */}
        <div className="px-5 py-3 border-t border-white/[0.08] text-[10px] text-gray-600">
          {documents.length} document{documents.length !== 1 ? 's' : ''} indexed for RAG retrieval
        </div>
      </div>
    </div>
  );
}
