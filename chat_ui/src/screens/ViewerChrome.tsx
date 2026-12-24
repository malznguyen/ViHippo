import { ArrowLeft, List, Maximize2, Minimize2, X } from "lucide-react";
import { IconButton } from "../components/IconButton";
import { Popover } from "../components/Popover";
import { PaneHeader } from "../layout/Frame";

export function ViewerHeader({
  so,
  abstract,
  stuck,
  tocOpen,
  toc,
  full,
  onBack,
  onClose,
  onToggleToc,
  onCloseToc,
  onToggleFull,
  onPickToc,
}: {
  so: string;
  abstract: string;
  stuck: boolean;
  tocOpen: boolean;
  toc: { dieu: number; pid: string; title: string }[];
  full: boolean;
  onBack?: () => void;
  onClose: () => void;
  onToggleToc: () => void;
  onCloseToc: () => void;
  onToggleFull: () => void;
  onPickToc: (pid: string) => void;
}) {
  return (
    <PaneHeader className="justify-between gap-2">
      <div className="flex min-w-0 items-center gap-2">
        {onBack ? (
          <IconButton label="Quay lại" className="lg:hidden" onClick={onBack}>
            <ArrowLeft className="size-4" strokeWidth={2} />
          </IconButton>
        ) : null}
        <span className="shrink-0 font-mono text-meta">{so}</span>
        {stuck && abstract ? (
          <span className="hidden min-w-0 truncate text-ui text-muted-foreground lg:inline">{abstract}</span>
        ) : null}
      </div>
      <div className="relative flex items-center">
        <IconButton label="Mục lục" onClick={onToggleToc}>
          <List className="size-4" strokeWidth={2} />
        </IconButton>
        <IconButton label={full ? "Thu nhỏ" : "Mở toàn trang"} className="max-lg:hidden" onClick={onToggleFull}>
          {full ? <Minimize2 className="size-4" strokeWidth={2} /> : <Maximize2 className="size-4" strokeWidth={2} />}
        </IconButton>
        <IconButton label="Đóng trình xem" onClick={onClose}>
          <X className="size-4" strokeWidth={2} />
        </IconButton>
        <Popover open={tocOpen} onClose={onCloseToc}>
          <ul className="scroll-fade py-1">
            {toc.map((item) => (
              <li key={item.pid}>
                <button
                  type="button"
                  className="flex w-full flex-col px-4 py-2 text-left hover:bg-accent-muted"
                  onClick={() => onPickToc(item.pid)}
                >
                  <span className="text-ui font-medium">Điều {item.dieu}</span>
                  {item.title ? <span className="truncate text-meta text-muted-foreground">{item.title}</span> : null}
                </button>
              </li>
            ))}
          </ul>
        </Popover>
      </div>
    </PaneHeader>
  );
}

export function Meta({ label, value, top }: { label: string; value: string; top?: boolean }) {
  return (
    <div className={`border-line px-4 py-3 odd:border-r ${top ? "border-t" : ""}`}>
      <dt className="text-meta text-muted-foreground">{label}</dt>
      <dd className="mt-1 font-mono text-ui tabular">{value}</dd>
    </div>
  );
}

export function TocMinimap({
  items,
  active,
}: {
  items: { dieu: number; pid: string; title: string }[];
  active: number | null;
}) {
  if (!items.length) return null;
  return (
    <div className="pointer-events-none hidden w-8 shrink-0 flex-col items-end justify-center gap-1 pr-2 lg:flex" aria-hidden>
      {items.map((item) => (
        <span
          key={item.pid}
          className={`block h-px w-5 origin-right bg-foreground ${active === item.dieu ? "opacity-100" : "opacity-30"}`}
          style={{ transform: `scaleX(${active === item.dieu ? 1 : 0.6})` }}
        />
      ))}
    </div>
  );
}
