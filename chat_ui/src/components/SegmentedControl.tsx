import { cn } from "../lib/cn";

export function SegmentedControl({
  value,
  onChange,
  options,
  label,
}: {
  value: string;
  onChange: (value: string) => void;
  options: { id: string; label: string }[];
  label: string;
}) {
  return (
    <div className="max-w-full overflow-x-auto">
      <div className="inline-flex w-max rounded-lg border border-border p-0.5" role="group" aria-label={label}>
      {options.map((opt) => (
        <button
          key={opt.id || "all"}
          type="button"
          aria-pressed={value === opt.id}
          onClick={() => onChange(opt.id)}
          className={cn(
            "rounded-md px-2.5 py-1.5 text-ui transition-[background-color,color] duration-150",
            value === opt.id ? "bg-accent font-medium" : "text-muted-foreground hover:bg-accent-muted hover:text-foreground",
          )}
        >
          {opt.label}
        </button>
      ))}
      </div>
    </div>
  );
}
