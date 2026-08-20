import React, { useState, useRef, useEffect } from 'react';
import { Pencil, Trash2, Check, X, Terminal } from 'lucide-react';

export function ConversationItem({
  conversation,
  isActive,
  onSelect,
  onRename,
  onDeleteRequest,
}) {
  const [isEditing, setIsEditing] = useState(false);
  const [editTitle, setEditTitle] = useState(conversation.title);
  const inputRef = useRef(null);

  useEffect(() => {
    setEditTitle(conversation.title);
  }, [conversation.title]);

  useEffect(() => {
    if (isEditing && inputRef.current) {
      inputRef.current.focus();
      inputRef.current.select();
    }
  }, [isEditing]);

  const handleSaveRename = (e) => {
    e?.stopPropagation();
    if (editTitle.trim() && editTitle.trim() !== conversation.title) {
      onRename(conversation.id, editTitle.trim());
    }
    setIsEditing(false);
  };

  const handleCancelRename = (e) => {
    e?.stopPropagation();
    setEditTitle(conversation.title);
    setIsEditing(false);
  };

  const handleKeyDown = (e) => {
    if (e.key === 'Enter') {
      handleSaveRename(e);
    } else if (e.key === 'Escape') {
      handleCancelRename(e);
    }
  };

  if (isEditing) {
    return (
      <div
        className="flex items-center gap-1.5 px-2.5 py-2 bg-black border border-white"
        onClick={(e) => e.stopPropagation()}
      >
        <input
          ref={inputRef}
          type="text"
          value={editTitle}
          onChange={(e) => setEditTitle(e.target.value)}
          onKeyDown={handleKeyDown}
          className="flex-1 bg-transparent text-xs text-white font-mono focus:outline-none px-1"
        />
        <button
          onClick={handleSaveRename}
          className="p-1 text-white hover:bg-white/20"
          title="Save title"
        >
          <Check className="w-3.5 h-3.5" />
        </button>
        <button
          onClick={handleCancelRename}
          className="p-1 text-gray-400 hover:text-white"
          title="Cancel"
        >
          <X className="w-3.5 h-3.5" />
        </button>
      </div>
    );
  }

  return (
    <div
      onClick={() => onSelect(conversation.id)}
      className={`group relative flex items-center justify-between px-3 py-2.5 cursor-pointer transition-all duration-150 border font-mono text-xs ${
        isActive
          ? 'bg-white text-black font-semibold border-white shadow-sm'
          : 'bg-transparent text-gray-400 hover:text-white border-transparent hover:border-white/15 hover:bg-white/[0.03]'
      }`}
    >
      <div className="flex items-center gap-2 min-w-0 flex-1 pr-2">
        <span className={`text-[10px] font-bold ${isActive ? 'text-black' : 'text-gray-600'}`}>
          {isActive ? '▶' : '•'}
        </span>
        <span className="truncate tracking-tight font-mono">{conversation.title || 'Untitled Session'}</span>
      </div>

      {/* Actions */}
      <div className="flex items-center gap-1 opacity-0 group-hover:opacity-100 transition-opacity">
        <button
          onClick={(e) => {
            e.stopPropagation();
            setIsEditing(true);
          }}
          className={`p-1 rounded-none hover:bg-black/10 ${isActive ? 'text-black' : 'text-gray-400 hover:text-white'}`}
          title="Rename session"
        >
          <Pencil className="w-3 h-3" />
        </button>
        <button
          onClick={(e) => {
            e.stopPropagation();
            onDeleteRequest(conversation);
          }}
          className={`p-1 rounded-none hover:bg-red-500 hover:text-white ${isActive ? 'text-black' : 'text-gray-400'}`}
          title="Delete session"
        >
          <Trash2 className="w-3 h-3" />
        </button>
      </div>
    </div>
  );
}
