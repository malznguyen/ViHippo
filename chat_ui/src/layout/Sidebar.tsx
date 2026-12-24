import { BookOpen, MessageSquarePlus, MoreHorizontal, X } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";
import { Button } from "../components/Button";
import { IconButton } from "../components/IconButton";
import { ThemeSwitcher } from "../components/ThemeSwitcher";
import { groupConversations } from "../lib/dates";
import { cn } from "../lib/cn";
import type { ThemeChoice } from "../theme";
import type { ConversationSummary } from "../types";
import { PaneHeader } from "./Frame";

export function Sidebar({
  conversations,
  fake,
  theme,
  documentCount,
  activeChatId,
  listingDocs,
  onTheme,
  onNew,
  onClose,
  onRename,
  onDelete,
}: {
  conversations: ConversationSummary[];
  fake: boolean;
  theme: ThemeChoice;
  documentCount: number;
  activeChatId: string | null;
  listingDocs: boolean;
  onTheme: (theme: ThemeChoice) => void;
  onNew: () => void;
  onClose: () => void;
  onRename: (id: string, title: string) => void;
  onDelete: (id: string) => void;
}) {
  const [menuId, setMenuId] = useState<string | null>(null);
  const [editId, setEditId] = useState<string | null>(null);
  const [editTitle, setEditTitle] = useState("");
  const groups = groupConversations(conversations);

  return (
    <>
      <PaneHeader className="justify-between" lined={false}>
        <div className="flex min-w-0 items-baseline gap-2">
          <Link to="/" className="font-medium tracking-tight" onClick={onClose}>
            ViHippo
          </Link>
          {fake ? <span className="font-mono text-meta text-muted-foreground">Dữ liệu giả lập</span> : null}
        </div>
        <IconButton label="Đóng" className="lg:hidden" onClick={onClose}>
          <X className="size-4" strokeWidth={2} />
        </IconButton>
      </PaneHeader>
      <div className="flex flex-col gap-1 px-4 py-3">
        <Button variant="outline" className="w-full justify-start" onClick={onNew}>
          <MessageSquarePlus className="size-4" strokeWidth={2} />
          Cuộc trò chuyện mới
        </Button>
        <Link
          to="/documents"
          onClick={onClose}
          className={cn(
            "flex items-center justify-between rounded-lg px-3 py-2 text-ui transition-colors duration-150 hover:bg-accent-muted",
            listingDocs && "bg-accent font-medium",
          )}
        >
          <span className="flex items-center gap-2">
            <BookOpen className="size-4" strokeWidth={2} />
            Văn bản
          </span>
          <span className="font-mono text-meta tabular text-muted-foreground">{documentCount}</span>
        </Link>
      </div>
      <nav className="scroll-fade min-h-0 flex-1 overflow-y-auto px-4" aria-label="Hội thoại">
        {groups.map((group) => (
          <div key={group.label} className="mb-3">
            <p className="px-3 py-1 text-meta text-muted-foreground">{group.label}</p>
            {group.items.map((conv) => (
              <ConversationRow
                key={conv.id}
                conv={conv}
                active={!listingDocs && activeChatId === conv.id}
                editing={editId === conv.id}
                editTitle={editTitle}
                menuOpen={menuId === conv.id}
                onClose={onClose}
                onEdit={() => {
                  setEditId(conv.id);
                  setEditTitle(conv.title);
                  setMenuId(null);
                }}
                onEditTitle={setEditTitle}
                onCommit={() => {
                  onRename(conv.id, editTitle);
                  setEditId(null);
                }}
                onCancel={() => setEditId(null)}
                onMenu={() => setMenuId(menuId === conv.id ? null : conv.id)}
                onDelete={() => {
                  onDelete(conv.id);
                  setMenuId(null);
                }}
              />
            ))}
          </div>
        ))}
      </nav>
      <div className="flex justify-center px-4 py-3">
        <ThemeSwitcher theme={theme} onTheme={onTheme} />
      </div>
    </>
  );
}

function ConversationRow({
  conv,
  active,
  editing,
  editTitle,
  menuOpen,
  onClose,
  onEdit,
  onEditTitle,
  onCommit,
  onCancel,
  onMenu,
  onDelete,
}: {
  conv: ConversationSummary;
  active: boolean;
  editing: boolean;
  editTitle: string;
  menuOpen: boolean;
  onClose: () => void;
  onEdit: () => void;
  onEditTitle: (value: string) => void;
  onCommit: () => void;
  onCancel: () => void;
  onMenu: () => void;
  onDelete: () => void;
}) {
  const inputRef = useRef<HTMLInputElement>(null);
  const skipBlur = useRef(false);
  useEffect(() => {
    if (editing) {
      skipBlur.current = false;
      inputRef.current?.focus();
    }
  }, [editing]);
  return (
    <div className={cn("group relative flex items-center rounded-lg", active ? "bg-accent" : "hover:bg-accent-muted")}>
      {editing ? (
        <input
          ref={inputRef}
          value={editTitle}
          onChange={(e) => onEditTitle(e.target.value)}
          onBlur={() => {
            if (skipBlur.current) return;
            onCommit();
          }}
          onKeyDown={(e) => {
            if (e.key === "Escape") {
              e.preventDefault();
              skipBlur.current = true;
              onCancel();
            }
            if (e.key === "Enter") {
              e.preventDefault();
              skipBlur.current = true;
              onCommit();
            }
          }}
          className="min-w-0 flex-1 bg-transparent px-3 py-2 text-ui outline-none"
          aria-label="Đổi tên cuộc trò chuyện"
        />
      ) : (
        <Link
          to={`/c/${conv.id}`}
          className={cn("min-w-0 flex-1 truncate px-3 py-2 text-ui", active && "font-medium")}
          onClick={onClose}
        >
          {conv.title}
        </Link>
      )}
      <IconButton label="Thêm thao tác" className="mr-1" onClick={onMenu}>
        <MoreHorizontal className="size-4" strokeWidth={2} />
      </IconButton>
      {menuOpen ? (
        <div className="absolute right-2 top-full z-[var(--z-popover)] rounded-lg border border-border bg-popover p-1 shadow-lg">
          <button type="button" className="block w-full rounded-md px-3 py-2 text-left text-ui hover:bg-accent-muted" onClick={onEdit}>
            Đổi tên
          </button>
          <button type="button" className="block w-full rounded-md px-3 py-2 text-left text-ui hover:bg-accent-muted" onClick={onDelete}>
            Xóa
          </button>
        </div>
      ) : null}
    </div>
  );
}
