import React, { useState } from 'react';
import { FileText, FileSpreadsheet, Presentation, Download, CheckCircle, AlertCircle, Loader } from 'lucide-react';
import { artifactApi } from '../../services/artifactApi';

const FORMAT_ICONS = {
  pdf: FileText,
  docx: FileText,
  xlsx: FileSpreadsheet,
  pptx: Presentation,
};

const FORMAT_COLORS = {
  pdf: 'text-red-400',
  docx: 'text-blue-400',
  xlsx: 'text-green-400',
  pptx: 'text-orange-400',
};

function formatFileSize(bytes) {
  if (!bytes || bytes === 0) return '0 B';
  const units = ['B', 'KB', 'MB', 'GB'];
  const i = Math.floor(Math.log(bytes) / Math.log(1024));
  return `${(bytes / Math.pow(1024, i)).toFixed(1)} ${units[i]}`;
}

export function ArtifactDownloadCard({ artifact }) {
  const [downloading, setDownloading] = useState(false);
  const [error, setError] = useState(null);

  if (!artifact) return null;

  const FormatIcon = FORMAT_ICONS[artifact.format] || FileText;
  const formatColor = FORMAT_COLORS[artifact.format] || 'text-gray-400';

  const handleDownload = async () => {
    setDownloading(true);
    setError(null);
    try {
      const artifactId = artifact.artifact_id || artifact.id;
      await artifactApi.downloadArtifact(artifactId, artifact.filename);
    } catch (e) {
      setError(e.message);
    } finally {
      setDownloading(false);
    }
  };

  const artifactId = artifact.artifact_id || artifact.id;
  const pageCount = artifact.page_count || artifact.validation?.page_count;
  const verificationScore = artifact.verification_score ?? artifact.verification?.quality_score;
  const isVerified = verificationScore != null ? verificationScore >= 0.7 : artifact.status === 'ready';

  return (
    <div className="my-2 bg-[#080808] border border-white/[0.08] max-w-sm">
      {/* Header */}
      <div className="flex items-center gap-2.5 px-4 py-3 border-b border-white/[0.06]">
        <FormatIcon className={`w-4 h-4 ${formatColor} shrink-0`} />
        <div className="min-w-0 flex-1">
          <p className="text-xs text-gray-200 font-medium truncate">{artifact.title || artifact.filename}</p>
          <p className="text-[10px] text-gray-600 truncate">{artifact.filename}</p>
        </div>
      </div>

      {/* Meta */}
      <div className="px-4 py-2.5 space-y-1.5">
        <div className="flex items-center gap-3 text-[10px] text-gray-500">
          <span className="uppercase font-mono">{artifact.format}</span>
          {pageCount && <span>{pageCount} pages</span>}
          <span>{formatFileSize(artifact.size_bytes)}</span>
        </div>
        <div className="flex items-center gap-1.5">
          {isVerified ? (
            <>
              <CheckCircle className="w-3 h-3 text-green-400" />
              <span className="text-[10px] text-green-400">Verified</span>
            </>
          ) : (
            <>
              <AlertCircle className="w-3 h-3 text-yellow-400" />
              <span className="text-[10px] text-yellow-400">Processing</span>
            </>
          )}
        </div>
      </div>

      {/* Download Button */}
      <div className="px-4 py-2.5 border-t border-white/[0.06]">
        <button
          onClick={handleDownload}
          disabled={downloading || artifact.status !== 'ready'}
          className="w-full flex items-center justify-center gap-2 px-3 py-2 text-xs font-medium text-white bg-purple-600 hover:bg-purple-500 disabled:opacity-40 disabled:cursor-not-allowed transition-colors"
        >
          {downloading ? (
            <>
              <Loader className="w-3.5 h-3.5 animate-spin" />
              Preparing download...
            </>
          ) : (
            <>
              <Download className="w-3.5 h-3.5" />
              Download {artifact.format?.toUpperCase()}
            </>
          )}
        </button>
        {error && (
          <p className="mt-1.5 text-[10px] text-red-400">{error}</p>
        )}
      </div>
    </div>
  );
}
