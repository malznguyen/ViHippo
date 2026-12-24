import type { ReactNode } from "react";
import { cn } from "../lib/cn";

export function PaneHeader({
  children,
  className,
  lined = true,
}: {
  children: ReactNode;
  className?: string;
  lined?: boolean;
}) {
  return (
    <div className={cn("flex h-[60px] shrink-0 items-center px-4", lined && "screen-line-bottom", className)}>
      {children}
    </div>
  );
}

export function ContentFrame({
  children,
  wide,
  plain,
  className,
}: {
  children: ReactNode;
  wide?: boolean;
  plain?: boolean;
  className?: string;
}) {
  return (
    <div
      className={cn(
        "mx-auto flex h-full min-h-0 w-full flex-col",
        plain ? "max-w-none" : cn("border-x border-line", wide ? "max-w-[64rem]" : "max-w-[48rem]"),
        className,
      )}
    >
      {children}
    </div>
  );
}
