import { useState, useRef, useEffect } from "react";

export interface Conversation {
  id: string;
  title: string;
  created_at: string;
  updated_at: string;
  message_count: number;
}

interface ConversationSidebarProps {
  conversations: Conversation[];
  conversationId: string | null;
  onNewChat: () => void;
  onSelect: (id: string) => void;
  onDelete: (id: string) => void;
  onRename: (id: string, title: string) => void;
}

export function ConversationSidebar({
  conversations,
  conversationId,
  onNewChat,
  onSelect,
  onDelete,
  onRename,
}: ConversationSidebarProps) {
  const [editingId, setEditingId] = useState<string | null>(null);
  const [editTitle, setEditTitle] = useState("");
  const inputRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    if (editingId && inputRef.current) {
      inputRef.current.focus();
      inputRef.current.select();
    }
  }, [editingId]);

  const startEdit = (id: string, title: string) => {
    setEditingId(id);
    setEditTitle(title);
  };

  const commitEdit = () => {
    if (editingId && editTitle.trim()) {
      onRename(editingId, editTitle.trim());
    }
    setEditingId(null);
  };

  return (
    <aside className="w-64 border-r border-white/10 flex flex-col bg-surface-2/50 shrink-0">
      <div className="p-3 border-b border-white/10">
        <button
          className="w-full bg-accent hover:bg-accent-light text-sm font-medium rounded-lg px-3 py-2 transition"
          onClick={onNewChat}
        >
          + New Chat
        </button>
      </div>
      <div className="flex-1 overflow-y-auto scrollbar-thin">
        {conversations.length === 0 && (
          <p className="text-xs text-gray-600 text-center py-8">No conversations yet</p>
        )}
        {conversations.map((conv) => (
          <button
            key={conv.id}
            className={`w-full text-left px-3 py-2.5 border-b border-white/5 hover:bg-white/5 transition group ${
              conv.id === conversationId ? "bg-accent/10" : ""
            }`}
            onClick={() => {
              if (editingId !== conv.id) onSelect(conv.id);
            }}
            onDoubleClick={() => startEdit(conv.id, conv.title)}
          >
            <div className="flex items-start justify-between">
              {editingId === conv.id ? (
                <input
                  ref={inputRef}
                  className="flex-1 text-sm bg-surface-2 rounded px-1 py-0.5 text-gray-200 outline-none border border-accent mr-2 min-w-0"
                  value={editTitle}
                  onChange={(e) => setEditTitle(e.target.value)}
                  onKeyDown={(e) => {
                    if (e.key === "Enter") commitEdit();
                    if (e.key === "Escape") setEditingId(null);
                    e.stopPropagation();
                  }}
                  onBlur={commitEdit}
                  onClick={(e) => e.stopPropagation()}
                />
              ) : (
                <span className="text-sm text-gray-300 truncate flex-1 mr-2">
                  {conv.title}
                </span>
              )}
              <button
                className="text-xs text-gray-600 hover:text-red-400 opacity-0 group-hover:opacity-100 transition shrink-0"
                onClick={(e) => {
                  e.stopPropagation();
                  onDelete(conv.id);
                }}
                aria-label={`Delete ${conv.title}`}
              >
                ×
              </button>
            </div>
            <span className="text-xs text-gray-600">
              {conv.message_count} msg
            </span>
          </button>
        ))}
      </div>
    </aside>
  );
}
