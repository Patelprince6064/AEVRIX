import React from 'react';
import { FileText, Table, FileCode, File, Trash2, Eye, Download } from 'lucide-react';

export const getFileIcon = (fileType) => {
  const t = (fileType || '').toLowerCase();
  if (['csv', 'tsv', 'xlsx', 'xls'].includes(t)) {
    return <Table className="w-4 h-4 text-emerald-400" />;
  }
  if (['json', 'py', 'js', 'html', 'css'].includes(t)) {
    return <FileCode className="w-4 h-4 text-amber-400" />;
  }
  if (['pdf', 'docx', 'doc', 'md', 'txt'].includes(t)) {
    return <FileText className="w-4 h-4 text-blue-400" />;
  }
  return <File className="w-4 h-4 text-zinc-400" />;
};

export default function FileCard({ file, onPreview, onDelete, isCompact = false }) {
  const sizeFormatted = file.size_bytes
    ? file.size_bytes < 1024 * 1024
      ? `${(file.size_bytes / 1024).toFixed(1)} KB`
      : `${(file.size_bytes / (1024 * 1024)).toFixed(2)} MB`
    : '';

  if (isCompact) {
    return (
      <div className="flex items-center gap-2 px-2.5 py-1.5 bg-[#0A0A0A] border border-white/[0.08] text-xs text-gray-300">
        {getFileIcon(file.file_type || file.type)}
        <span className="truncate max-w-[150px]">{file.original_filename || file.filename || file.name}</span>
        {sizeFormatted && <span className="text-gray-500 text-[10px]">{sizeFormatted}</span>}
        {onDelete && (
          <button
            onClick={() => onDelete(file.id)}
            className="hover:text-red-400 transition-colors p-0.5"
            title="Remove"
          >
            <Trash2 className="w-3 h-3" />
          </button>
        )}
      </div>
    );
  }

  return (
    <div className="flex items-center justify-between p-3 bg-[#080808] border border-white/[0.08] hover:border-white/[0.15] transition-all group">
      <div className="flex items-center gap-3 min-w-0">
        <div className="p-2 bg-[#0A0A0A] border border-white/[0.06] flex-shrink-0">
          {getFileIcon(file.file_type || file.type)}
        </div>
        <div className="min-w-0">
          <p className="text-sm text-gray-200 truncate">
            {file.original_filename || file.filename || file.name}
          </p>
          <div className="flex items-center gap-2 text-xs text-gray-500 mt-0.5">
            <span className="text-[10px]">
              {file.file_type || file.type}
            </span>
            {sizeFormatted && <span>{sizeFormatted}</span>}
          </div>
        </div>
      </div>

      <div className="flex items-center gap-1 opacity-0 group-hover:opacity-100 transition-opacity">
        {onPreview && (
          <button
            onClick={() => onPreview(file)}
            className="p-1.5 text-gray-500 hover:text-white transition-colors"
            title="Preview"
          >
            <Eye className="w-4 h-4" />
          </button>
        )}
        <a
          href={`http://127.0.0.1:8000/api/files/${file.id}/download`}
          target="_blank"
          rel="noopener noreferrer"
          className="p-1.5 text-gray-500 hover:text-white transition-colors"
          title="Download"
        >
          <Download className="w-4 h-4" />
        </a>
        {onDelete && (
          <button
            onClick={() => onDelete(file.id)}
            className="p-1.5 text-gray-500 hover:text-red-400 transition-colors"
            title="Delete"
          >
            <Trash2 className="w-4 h-4" />
          </button>
        )}
      </div>
    </div>
  );
}
