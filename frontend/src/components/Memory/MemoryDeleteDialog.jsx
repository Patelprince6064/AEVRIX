import React from 'react';
import { Modal } from '../common/Modal';

export function MemoryDeleteDialog({ isOpen, onClose, onConfirm, memory }) {
  if (!memory) return null;

  return (
    <Modal
      isOpen={isOpen}
      onClose={onClose}
      title="DELETE MEMORY"
      footer={
        <>
          <button
            onClick={onClose}
            className="px-3.5 py-1.5 font-mono text-xs uppercase tracking-wider text-gray-400 hover:text-white border border-white/20 transition-colors"
          >
            Cancel
          </button>
          <button
            onClick={() => onConfirm(memory.id)}
            className="px-3.5 py-1.5 font-mono text-xs uppercase tracking-wider text-black bg-white hover:bg-red-500 hover:text-white transition-colors font-bold"
          >
            Delete
          </button>
        </>
      }
    >
      <div className="space-y-3 font-mono text-xs text-gray-300">
        <p>
          Are you sure you want to deactivate and delete this memory? It will no longer be retrieved in future sessions.
        </p>
        <div className="p-3 bg-[#080808] border border-white/10 text-gray-200 text-[11px] italic">
          "{memory.content}"
        </div>
      </div>
    </Modal>
  );
}
