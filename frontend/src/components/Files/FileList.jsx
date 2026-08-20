import React from 'react';
import FileCard from './FileCard';

export default function FileList({ files = [], onPreview, onDelete }) {
  if (!files || files.length === 0) {
    return (
      <div className="py-6 text-center text-xs text-zinc-500 font-mono">
        No files attached to this session.
      </div>
    );
  }

  return (
    <div className="flex flex-col gap-2">
      {files.map((file) => (
        <FileCard
          key={file.id}
          file={file}
          onPreview={onPreview}
          onDelete={onDelete}
        />
      ))}
    </div>
  );
}
