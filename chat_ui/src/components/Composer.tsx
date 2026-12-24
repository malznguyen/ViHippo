import { ArrowUp } from "lucide-react";
import { useEffect, useRef } from "react";
import { cn } from "../lib/cn";
import type { School } from "../types";
import { SchoolPicker } from "./SchoolPicker";

export function Composer({
  draft,
  setDraft,
  busy,
  onSend,
  autoFocus,
  disabled = false,
  schools,
  school,
  onSchool,
  menuPlacement = "top",
}: {
  draft: string;
  setDraft: (value: string) => void;
  busy: boolean;
  onSend: () => void;
  autoFocus?: boolean;
  disabled?: boolean;
  schools: School[];
  school: string;
  onSchool: (value: string) => void;
  menuPlacement?: "top" | "bottom";
}) {
  const ref = useRef<HTMLTextAreaElement>(null);
  useEffect(() => {
    const el = ref.current;
    if (!el) return;
    el.style.height = "0px";
    el.style.height = `${Math.min(el.scrollHeight, 6 * 24)}px`;
  }, [draft]);
  useEffect(() => {
    if (autoFocus) ref.current?.focus();
  }, [autoFocus]);

  return (
    <div
      className={cn(
        "relative rounded-[var(--radius-composer)] border border-input bg-background",
        "transition-[border-color] duration-150 focus-within:border-foreground",
      )}
      onMouseDown={(event) => {
        if ((event.target as HTMLElement).closest("button,[role=listbox]")) return;
        if (event.target !== ref.current) {
          event.preventDefault();
          ref.current?.focus();
        }
      }}
    >
      <label className="sr-only" htmlFor="composer">
        Câu hỏi
      </label>
      <textarea
        id="composer"
        ref={ref}
        rows={1}
        autoFocus={autoFocus}
        value={draft}
        onChange={(e) => setDraft(e.target.value)}
        onKeyDown={(e) => {
          if (e.key === "Enter" && !e.shiftKey && !e.nativeEvent.isComposing && e.keyCode !== 229) {
            e.preventDefault();
            if (!busy && !disabled) onSend();
          }
        }}
        placeholder={disabled ? "Chat tạm dừng" : "Nhập câu hỏi"}
        disabled={disabled}
        className="block max-h-36 min-h-11 w-full resize-none bg-transparent px-4 pt-3 pb-1 text-ui outline-none"
      />
      <div className="flex items-center justify-between gap-2 px-2 pb-2">
        <SchoolPicker schools={schools} value={school} onChange={onSchool} placement={menuPlacement} />
      <button
        type="button"
        aria-label="Gửi"
        title="Enter để gửi, Shift+Enter để xuống dòng"
        disabled={disabled || busy || !draft.trim()}
        onClick={onSend}
        className="flex size-8 shrink-0 items-center justify-center rounded-full bg-primary text-primary-foreground transition-[opacity,transform] duration-150 hover:opacity-90 active:scale-[0.98] disabled:opacity-50"
      >
        <ArrowUp className="size-4" strokeWidth={2} />
      </button>
      </div>
    </div>
  );
}
