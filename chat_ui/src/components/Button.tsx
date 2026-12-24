import { forwardRef, type ButtonHTMLAttributes, type ReactNode } from "react";
import { cn } from "../lib/cn";

type Props = ButtonHTMLAttributes<HTMLButtonElement> & {
  variant?: "solid" | "outline" | "ghost";
  children: ReactNode;
};

export const Button = forwardRef<HTMLButtonElement, Props>(function Button(
  { variant = "outline", className, children, ...props },
  ref,
) {
  return (
    <button
      ref={ref}
      type="button"
      className={cn(
        "inline-flex items-center justify-center gap-2 rounded-lg px-3 py-2 text-ui font-medium",
        "transition-[color,background-color,border-color,transform,opacity] duration-150",
        "active:scale-[0.98] disabled:opacity-50",
        variant === "solid" && "bg-primary text-primary-foreground hover:opacity-90",
        variant === "outline" && "border border-border bg-background hover:bg-accent-muted",
        variant === "ghost" && "hover:bg-accent-muted",
        className,
      )}
      {...props}
    >
      {children}
    </button>
  );
});
