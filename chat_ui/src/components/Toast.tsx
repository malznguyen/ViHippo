import { Button } from "./Button";

export function Toast({
  message,
  action,
  onAction,
}: {
  message: string;
  action?: string;
  onAction?: () => void;
}) {
  return (
    <div
      className="fixed bottom-4 left-1/2 z-[var(--z-toast)] flex -translate-x-1/2 items-center gap-3 rounded-xl border border-border bg-popover px-4 py-3 shadow-lg"
      role="status"
    >
      <span className="text-ui">{message}</span>
      {action && onAction ? (
        <Button variant="ghost" onClick={onAction}>
          {action}
        </Button>
      ) : null}
    </div>
  );
}
