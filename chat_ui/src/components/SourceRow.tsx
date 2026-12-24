import type { Source } from "../types";
import { StatusMark } from "./StatusMark";
import { cn } from "../lib/cn";

export function sourceLocator(src: Source): string {
  return src.locator || src.citation;
}

export function sourceTitle(src: Source): string {
  const title = src.doc_title || src.citation;
  return src.unit ? `${src.unit} · ${title}` : title;
}

export function sourceChipLabel(src: Source): string {
  return `${src.n}  ${sourceLocator(src)} · ${sourceTitle(src)}`;
}

export function needsStatus(status: string): boolean {
  return status === "amended" || status === "repealed" || status === "expired" || status === "doc_expired" || status === "not_yet";
}

export function SourceChip({
  src,
  current,
  onOpen,
}: {
  src: Source;
  current?: boolean;
  onOpen: (src: Source, button: HTMLButtonElement) => void;
}) {
  const label = sourceChipLabel(src);
  return (
    <button
      type="button"
      title={label}
      aria-current={current ? "true" : undefined}
      onClick={(e) => onOpen(src, e.currentTarget)}
      className={cn(
        "inline-flex max-w-full min-h-8 items-center gap-1.5 rounded-lg px-2.5 py-1 text-meta max-lg:min-h-10",
        "transition-[background-color,color] duration-150",
        current ? "bg-accent text-foreground" : "bg-muted text-foreground hover:bg-accent",
      )}
    >
      <span className="font-mono tabular">{src.n}</span>
      <span className="min-w-0 truncate">
        {sourceLocator(src)} · {sourceTitle(src)}
      </span>
      {needsStatus(src.status) ? <StatusMark status={src.status} className="shrink-0 whitespace-nowrap" /> : null}
    </button>
  );
}

export function SourceRow({
  src,
  current,
  onOpen,
}: {
  src: Source;
  current?: boolean;
  onOpen: (src: Source, button: HTMLButtonElement) => void;
}) {
  return (
    <button
      type="button"
      aria-current={current ? "true" : undefined}
      onClick={(e) => onOpen(src, e.currentTarget)}
      className={cn(
        "flex w-full items-start gap-3 rounded-lg px-3 py-3 text-left",
        "transition-[background-color] duration-150 hover:bg-accent-muted",
        current && "bg-accent",
      )}
    >
      <span className="w-5 shrink-0 font-mono text-meta tabular text-muted-foreground">{src.n}</span>
      <span className="min-w-0 flex-1">
        <span className="block truncate text-ui font-medium">{sourceLocator(src)}</span>
        <span className="mt-0.5 block truncate text-meta text-muted-foreground">{sourceTitle(src)}</span>
      </span>
      <StatusMark status={src.status} className="shrink-0" />
    </button>
  );
}
