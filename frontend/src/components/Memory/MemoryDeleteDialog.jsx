import React from 'react';
import { Modal } from '../common/Modal';

export function MemoryDeleteDialog({ isOpen, onClose, onConfirm, memory }) {
  if (!memory) return null;

  return (
    <Modal
      isOpen={isOpen}
      onClose={onClose}
      title="Delete Memory"
      footer={
        <>
          <button
            onClick={onClose}
            className="px-3.5 py-1.5 text-xs text-gray-400 hover:text-white border border-white/10 hover:border-white/20 transition-colors"
          >
            Cancel
          </button>
          <button
            onClick={() => onConfirm(memory.id)}
            className="px-3.5 py-1.5 text-xs text-white bg-red-600 hover:bg-red-500 transition-colors"
          >
            Delete
          </button>
        </>
      }
    >
      <div className="space-y-3 text-xs text-gray-300">
        <p>
          Delete this memory? It will no longer be retrieved in future sessions.
        </p>
        <div className="p-3 bg-[#050505] border border-white/[0.06] text-gray-400 text-[11px]">
          "{memory.content}"
        </div>
      </div>
    </Modal>
  );
}
