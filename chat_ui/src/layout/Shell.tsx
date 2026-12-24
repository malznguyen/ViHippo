import { Menu } from "lucide-react";
import { useEffect, useRef, useState, type ReactNode } from "react";
import { IconButton } from "../components/IconButton";
import { Sidebar } from "./Sidebar";
import { ContentFrame, PaneHeader } from "./Frame";
import type { ThemeChoice } from "../theme";
import type { ConversationSummary } from "../types";
import { cn } from "../lib/cn";

export function Shell({
  conversations,
  fake,
  theme,
  documentCount,
  drawerOpen,
  header,
  wide,
  plain,
  fullViewer,
  activeChatId,
  listingDocs,
  viewer,
  onTheme,
  onNew,
  onDrawer,
  onRename,
  onDelete,
  children,
}: {
  conversations: ConversationSummary[];
  fake: boolean;
  theme: ThemeChoice;
  documentCount: number;
  drawerOpen: boolean;
  header: ReactNode;
  wide?: boolean;
  plain?: boolean;
  fullViewer?: boolean;
  activeChatId: string | null;
  listingDocs: boolean;
  viewer?: ReactNode;
  onTheme: (theme: ThemeChoice) => void;
  onNew: () => void;
  onDrawer: (open: boolean) => void;
  onRename: (id: string, title: string) => void;
  onDelete: (id: string) => void;
  children: ReactNode;
}) {
  const drawerRef = useRef<HTMLElement>(null);
  const openBtn = useRef<HTMLButtonElement>(null);
  const [narrow, setNarrow] = useState(() => window.matchMedia("(max-width: 1023px)").matches);

  useEffect(() => {
    const mq = window.matchMedia("(max-width: 1023px)");
    const onChange = () => setNarrow(mq.matches);
    mq.addEventListener("change", onChange);
    return () => mq.removeEventListener("change", onChange);
  }, []);

  useEffect(() => {
    if (!drawerOpen) return;
    const root = drawerRef.current;
    const first = root?.querySelector<HTMLElement>("a,button,input");
    first?.focus();
    function onKey(e: KeyboardEvent) {
      if (e.key === "Escape") onDrawer(false);
      if (e.key !== "Tab" || !root) return;
      const nodes = [...root.querySelectorAll<HTMLElement>("a,button,input,textarea")].filter(
        (el) => !el.hasAttribute("disabled"),
      );
      if (!nodes.length) return;
      const firstNode = nodes[0];
      const lastNode = nodes[nodes.length - 1];
      if (e.shiftKey && document.activeElement === firstNode) {
        e.preventDefault();
        lastNode.focus();
      } else if (!e.shiftKey && document.activeElement === lastNode) {
        e.preventDefault();
        firstNode.focus();
      }
    }
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [drawerOpen, onDrawer]);

  function closeDrawer() {
    onDrawer(false);
    requestAnimationFrame(() => openBtn.current?.focus());
  }

  return (
    <div className="flex h-full min-h-0 bg-background text-foreground">
      <aside
        ref={drawerRef}
        inert={narrow && !drawerOpen ? true : undefined}
        className={cn(
          "pane fixed inset-y-0 left-0 z-[var(--z-drawer)] flex w-[264px] flex-col border-r border-line bg-background lg:relative",
          "transition-transform duration-200 lg:static lg:translate-x-0",
          drawerOpen ? "translate-x-0" : "-translate-x-full",
        )}
      >
        <Sidebar
          conversations={conversations}
          fake={fake}
          theme={theme}
          documentCount={documentCount}
          activeChatId={activeChatId}
          listingDocs={listingDocs}
          onTheme={onTheme}
          onNew={onNew}
          onClose={closeDrawer}
          onRename={onRename}
          onDelete={onDelete}
        />
      </aside>
      {drawerOpen ? (
        <button
          type="button"
          className="fixed inset-0 z-[var(--z-header)] bg-foreground/20 lg:hidden"
          aria-label="Đóng danh sách hội thoại"
          onClick={closeDrawer}
        />
      ) : null}

      <div className="flex min-w-0 flex-1 flex-col">
        <div className="flex min-h-0 flex-1">
          <main className={cn("pane flex min-w-0 flex-1 flex-col", viewer ? "max-lg:hidden" : "", fullViewer ? "lg:hidden" : "")}>
            <PaneHeader className="gap-2" lined={!plain}>
              <IconButton ref={openBtn} label="Mở danh sách hội thoại" className="lg:hidden" onClick={() => onDrawer(true)}>
                <Menu className="size-4" strokeWidth={2} />
              </IconButton>
              <div className={cn("min-w-0 flex-1 truncate text-ui", plain ? "text-muted-foreground" : "font-medium")}>{header}</div>
            </PaneHeader>
            <div className="min-h-0 flex-1">
              <ContentFrame wide={wide} plain={plain}>
                {children}
              </ContentFrame>
            </div>
          </main>
          {viewer}
        </div>
      </div>
    </div>
  );
}
