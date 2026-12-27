import { Check, ChevronDown } from "lucide-react";
import { useEffect, useId, useRef, useState, type CSSProperties, type KeyboardEvent } from "react";
import { cn } from "../lib/cn";
import type { School } from "../types";

const GAP = 8;
const MAX_HEIGHT = 288;

/** Vị trí theo khung nhìn, để khung cha có overflow không cắt menu. */
function menuStyle(button: HTMLElement, placement: "top" | "bottom", align: "left" | "right"): CSSProperties {
  const box = button.getBoundingClientRect();
  const width = document.documentElement.clientWidth;
  const height = window.innerHeight;
  const room = (placement === "top" ? box.top : height - box.bottom) - GAP * 2;
  return {
    maxHeight: Math.min(MAX_HEIGHT, room),
    ...(placement === "top" ? { bottom: height - box.top + GAP } : { top: box.bottom + GAP }),
    ...(align === "right" ? { right: width - box.right } : { left: box.left }),
  };
}

/** Chọn trường cho câu hỏi hoặc danh sách văn bản. Giá trị rỗng là mọi trường. */
export function SchoolPicker({
  schools,
  value,
  onChange,
  placement = "bottom",
  align = "left",
  className,
}: {
  schools: School[];
  value: string;
  onChange: (value: string) => void;
  placement?: "top" | "bottom";
  align?: "left" | "right";
  className?: string;
}) {
  const [open, setOpen] = useState(false);
  const [active, setActive] = useState(0);
  const [style, setStyle] = useState<CSSProperties>({});
  const root = useRef<HTMLDivElement>(null);
  const button = useRef<HTMLButtonElement>(null);
  const list = useRef<HTMLUListElement>(null);
  const id = useId();
  const known = !value || schools.some((school) => school.name === value);
  const options = [
    { name: "", label: "Mọi trường", count: null as number | null },
    ...(known ? [] : [{ name: value, label: value, count: 0 }]),
    ...schools.map((school) => ({ name: school.name, label: school.name, count: school.count })),
  ];

  useEffect(() => {
    if (!open) return;
    list.current?.focus({ preventScroll: true });
    function onDown(event: MouseEvent) {
      if (!root.current?.contains(event.target as Node)) setOpen(false);
    }
    // Nút dời chỗ thì đóng menu; cuộn trong danh sách hoặc vùng khác thì giữ.
    function onScroll(event: Event) {
      if ((event.target as Node).contains(root.current)) setOpen(false);
    }
    function onResize() {
      setOpen(false);
    }
    window.addEventListener("mousedown", onDown);
    window.addEventListener("scroll", onScroll, true);
    window.addEventListener("resize", onResize);
    return () => {
      window.removeEventListener("mousedown", onDown);
      window.removeEventListener("scroll", onScroll, true);
      window.removeEventListener("resize", onResize);
    };
  }, [open]);

  useEffect(() => {
    if (open) document.getElementById(`${id}-${active}`)?.scrollIntoView({ block: "nearest" });
  }, [open, active, id]);

  function show() {
    if (button.current) setStyle(menuStyle(button.current, placement, align));
    setActive(Math.max(0, options.findIndex((option) => option.name === value)));
    setOpen(true);
  }

  function close() {
    setOpen(false);
    button.current?.focus();
  }

  function pick(index: number) {
    onChange(options[index].name);
    close();
  }

  function onListKey(event: KeyboardEvent) {
    const last = options.length - 1;
    const next: Record<string, number> = {
      ArrowDown: Math.min(active + 1, last),
      ArrowUp: Math.max(active - 1, 0),
      Home: 0,
      End: last,
    };
    if (event.key in next) {
      event.preventDefault();
      setActive(next[event.key]);
    } else if (event.key === "Enter" || event.key === " ") {
      event.preventDefault();
      pick(active);
    } else if (event.key === "Escape") {
      event.preventDefault();
      event.stopPropagation();
      close();
    } else if (event.key === "Tab") {
      setOpen(false);
    }
  }

  return (
    <div ref={root} className={cn("relative min-w-0", className)}>
      <button
        ref={button}
        type="button"
        aria-haspopup="listbox"
        aria-expanded={open}
        aria-label={`Trường: ${value || "Mọi trường"}`}
        onClick={() => (open ? close() : show())}
        onKeyDown={(event) => {
          if (!open && (event.key === "ArrowDown" || event.key === "ArrowUp")) {
            event.preventDefault();
            show();
          }
        }}
        className={cn(
          "flex h-8 max-w-full items-center gap-1.5 rounded-full px-3 text-ui transition-colors duration-150 hover:bg-accent-muted hover:text-foreground",
          value ? "text-foreground" : "text-muted-foreground",
        )}
      >
        <span className="truncate">{value || "Mọi trường"}</span>
        <ChevronDown className="size-4 shrink-0" strokeWidth={2} />
      </button>
      {open ? (
        <ul
          ref={list}
          role="listbox"
          tabIndex={-1}
          aria-label="Chọn trường"
          aria-activedescendant={`${id}-${active}`}
          onKeyDown={onListKey}
          style={style}
          className="fixed z-[var(--z-popover)] w-72 max-w-[calc(100vw-3rem)] overflow-y-auto rounded-xl border border-border bg-popover p-1 shadow-lg outline-none"
        >
          {options.map((option, index) => (
            <li
              key={option.name || "all"}
              id={`${id}-${index}`}
              role="option"
              aria-selected={option.name === value}
              onMouseMove={() => setActive(index)}
              onClick={() => pick(index)}
              className={cn("flex cursor-default items-center gap-2 rounded-lg px-3 py-2 text-ui", index === active && "bg-accent-muted")}
            >
              <Check className={cn("size-4 shrink-0", option.name !== value && "opacity-0")} strokeWidth={2} />
              <span className="min-w-0 flex-1 truncate">{option.label}</span>
              {option.count === null ? null : <span className="font-mono text-meta tabular text-muted-foreground">{option.count}</span>}
            </li>
          ))}
        </ul>
      ) : null}
    </div>
  );
}
