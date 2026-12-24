import { Ban, CircleCheck, Clock, PencilLine } from "lucide-react";
import { STATUS_LABELS } from "../types";
import { cn } from "../lib/cn";

const ICONS = {
  valid: CircleCheck,
  amended: PencilLine,
  repealed: Ban,
  doc_expired: Ban,
  expired: Ban,
  not_yet: Clock,
} as const;

export function StatusMark({ status, className }: { status: string; className?: string }) {
  const Icon = ICONS[status as keyof typeof ICONS] ?? CircleCheck;
  const attention = status === "amended" || status === "repealed" || status === "expired" || status === "doc_expired" || status === "not_yet";
  const iconColor =
    status === "valid" ? "text-success" : status === "not_yet" ? "text-info" : status === "amended" ? "text-foreground" : "text-destructive";
  const textColor =
    status === "valid" ? "text-muted-foreground" : status === "amended" || status === "not_yet" ? "text-foreground" : "text-destructive";
  return (
    <span className={cn("inline-flex items-center gap-1 text-meta", attention ? textColor : "text-muted-foreground", className)}>
      <Icon className={cn("size-3.5", iconColor)} strokeWidth={2} aria-hidden />
      <span>{STATUS_LABELS[status] ?? status}</span>
    </span>
  );
}
