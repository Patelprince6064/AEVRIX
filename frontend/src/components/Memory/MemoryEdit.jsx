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
      title={memory ? 'Edit Memory' : 'New Memory'}
      footer={
        <>
          <button
            onClick={onClose}
            className="px-3.5 py-1.5 text-xs text-gray-400 hover:text-white border border-white/10 hover:border-white/20 transition-colors"
          >
            Cancel
          </button>
          <button
            onClick={handleSubmit}
            className="px-3.5 py-1.5 text-xs text-black bg-white hover:bg-gray-200 transition-colors"
          >
            Save
          </button>
        </>
      }
    >
      <form onSubmit={handleSubmit} className="space-y-4 text-xs">
        {error && (
          <div className="p-2 bg-red-950/30 border border-red-900/50 text-red-300 text-[11px]">
            {error}
          </div>
        )}

        <div className="space-y-1.5">
          <label className="text-gray-500 text-[11px]">
            Content
          </label>
          <textarea
            rows={4}
            value={content}
            onChange={(e) => setContent(e.target.value)}
            placeholder="e.g. Project AEVRIX uses PostgreSQL database."
            className="w-full p-2.5 bg-[#050505] border border-white/[0.08] text-white placeholder:text-gray-600 focus:outline-none focus:border-white/[0.2] leading-relaxed resize-none"
          />
        </div>

        <div className="grid grid-cols-2 gap-3">
          <div className="space-y-1.5">
            <label className="text-gray-500 text-[11px]">
              Category
            </label>
            <select
              value={memoryType}
              onChange={(e) => setMemoryType(e.target.value)}
              className="w-full p-2 bg-[#050505] border border-white/[0.08] text-white focus:outline-none focus:border-white/[0.2]"
            >
              <option value="preference">Preference</option>
              <option value="project">Project</option>
              <option value="semantic">Semantic Fact</option>
              <option value="episodic">Episodic</option>
              <option value="knowledge">Knowledge</option>
              <option value="procedural">Procedural</option>
              <option value="conversational">Conversational</option>
            </select>
          </div>

          <div className="space-y-1.5">
            <label className="text-gray-500 text-[11px]">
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
