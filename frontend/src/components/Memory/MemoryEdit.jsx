import React, { useState, useEffect } from 'react';
import { Modal } from '../common/Modal';

export function MemoryEdit({ isOpen, onClose, onSave, memory }) {
  const [content, setContent] = useState('');
  const [memoryType, setMemoryType] = useState('semantic');
  const [importance, setImportance] = useState(0.8);
  const [error, setError] = useState('');

  useEffect(() => {
    if (memory) {
      setContent(memory.content || '');
      setMemoryType(memory.memory_type || 'semantic');
      setImportance(memory.importance || 0.8);
    } else {
      setContent('');
      setMemoryType('semantic');
      setImportance(0.8);
    }
    setError('');
  }, [memory, isOpen]);

  const handleSubmit = (e) => {
    e.preventDefault();
    if (!content.trim()) {
      setError('Content cannot be empty');
      return;
    }
    onSave({
      content: content.trim(),
      memory_type: memoryType,
      importance: Number(importance),
    });
  };

  return (
    <Modal
      isOpen={isOpen}
      onClose={onClose}
      title={memory ? 'EDIT MEMORY' : 'CREATE MEMORY'}
      footer={
        <>
          <button
            onClick={onClose}
            className="px-3.5 py-1.5 font-mono text-xs uppercase tracking-wider text-gray-400 hover:text-white border border-white/20 transition-colors"
          >
            Cancel
          </button>
          <button
            onClick={handleSubmit}
            className="px-3.5 py-1.5 font-mono text-xs uppercase tracking-wider text-black bg-white hover:bg-gray-200 transition-colors font-bold"
          >
            Save
          </button>
        </>
      }
    >
      <form onSubmit={handleSubmit} className="space-y-4 font-mono text-xs">
        {error && (
          <div className="p-2 bg-red-950/60 border border-red-800/60 text-red-300 text-[11px]">
            {error}
          </div>
        )}

        <div className="space-y-1.5">
          <label className="text-gray-400 uppercase tracking-wider text-[10px]">
            Memory Content
          </label>
          <textarea
            rows={4}
            value={content}
            onChange={(e) => setContent(e.target.value)}
            placeholder="e.g. Project NOVA uses PostgreSQL database."
            className="w-full p-2.5 bg-[#050505] border border-white/20 text-white placeholder:text-gray-600 focus:outline-none focus:border-white leading-relaxed resize-none"
          />
        </div>

        <div className="grid grid-cols-2 gap-3">
          <div className="space-y-1.5">
            <label className="text-gray-400 uppercase tracking-wider text-[10px]">
              Category
            </label>
            <select
              value={memoryType}
              onChange={(e) => setMemoryType(e.target.value)}
              className="w-full p-2 bg-[#050505] border border-white/20 text-white focus:outline-none focus:border-white"
            >
              <option value="preference">Preference</option>
              <option value="project">Project</option>
              <option value="semantic">Semantic Fact</option>
              <option value="episodic">Episodic</option>
              <option value="knowledge">Knowledge</option>
            </select>
          </div>

          <div className="space-y-1.5">
            <label className="text-gray-400 uppercase tracking-wider text-[10px]">
              Importance: {Math.round(importance * 100)}%
            </label>
            <input
              type="range"
              min="0.1"
              max="1.0"
              step="0.05"
              value={importance}
              onChange={(e) => setImportance(e.target.value)}
              className="w-full accent-white mt-2"
            />
          </div>
        </div>
      </form>
    </Modal>
  );
}
