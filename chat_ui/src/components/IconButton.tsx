import { forwardRef, type ButtonHTMLAttributes, type ReactNode } from "react";
import { cn } from "../lib/cn";

type Props = ButtonHTMLAttributes<HTMLButtonElement> & {
  label: string;
  children: ReactNode;
};

export const IconButton = forwardRef<HTMLButtonElement, Props>(function IconButton(
  { label, className, children, ...props },
  ref,
) {
  return (
    <button
      ref={ref}
      type="button"
      aria-label={label}
      title={label}
      className={cn(
        "inline-flex size-8 items-center justify-center rounded-lg text-foreground",
        "transition-[color,background-color,transform] duration-150",
        "hover:bg-accent-muted active:scale-[0.98] disabled:opacity-50",
        "max-lg:min-h-11 max-lg:min-w-11",
        className,
      )}
      {...props}
    >
      {children}
    </button>
  );
});
