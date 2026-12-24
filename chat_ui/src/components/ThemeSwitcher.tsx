import { Monitor, Moon, Sun } from "lucide-react";
import type { ThemeChoice } from "../theme";
import { cn } from "../lib/cn";

const OPTIONS: { id: ThemeChoice; label: string; icon: typeof Sun }[] = [
  { id: "light", label: "Sáng", icon: Sun },
  { id: "dark", label: "Tối", icon: Moon },
  { id: "system", label: "Hệ thống", icon: Monitor },
];

export function ThemeSwitcher({ theme, onTheme }: { theme: ThemeChoice; onTheme: (theme: ThemeChoice) => void }) {
  const index = OPTIONS.findIndex((opt) => opt.id === theme);
  return (
    <div className="relative inline-flex rounded-full border border-border p-0.5" role="group" aria-label="Giao diện">
      <span
        className="absolute top-0.5 bottom-0.5 w-8 rounded-full bg-accent transition-transform duration-200"
        style={{ transform: `translateX(${Math.max(0, index) * 32}px)` }}
      />
      {OPTIONS.map((opt) => {
        const Icon = opt.icon;
        return (
          <button
            key={opt.id}
            type="button"
            aria-label={opt.label}
            aria-pressed={theme === opt.id}
            onClick={() => onTheme(opt.id)}
            className={cn(
              "relative flex size-8 items-center justify-center rounded-full",
              "transition-colors duration-150",
              theme === opt.id ? "text-foreground" : "text-muted-foreground hover:text-foreground",
            )}
          >
            <Icon className="size-4" strokeWidth={2} />
          </button>
        );
      })}
    </div>
  );
}
