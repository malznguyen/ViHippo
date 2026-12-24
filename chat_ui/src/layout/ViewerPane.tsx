import { useEffect, useRef } from "react";
import { ViewerScreen } from "../screens/ViewerScreen";
import type { StatusPayload, UploadJob } from "../types";

const WIDTH_KEY = "vihippo-viewer-width";

export function readViewerWidth(): number {
  const stored = Number(localStorage.getItem(WIDTH_KEY));
  if (stored >= 0.28 && stored <= 0.7) return stored;
  return 0.42;
}

export function ViewerPane({
  width,
  full,
  onWidth,
  referenceDate,
  status,
  conversationId,
  deleteFailure,
  onClose,
  onBack,
  onDeleteStarted,
}: {
  width: number;
  full?: boolean;
  onWidth: (value: number) => void;
  referenceDate: string;
  status?: StatusPayload | null;
  conversationId: string | null;
  deleteFailure: string | null;
  onClose: () => void;
  onBack?: () => void;
  onDeleteStarted: (job: UploadJob) => void;
}) {
  const dragging = useRef(false);

  useEffect(() => {
    localStorage.setItem(WIDTH_KEY, String(width));
  }, [width]);

  useEffect(() => {
    function move(e: PointerEvent) {
      if (!dragging.current) return;
      const ratio = 1 - e.clientX / window.innerWidth;
      onWidth(Math.min(0.7, Math.max(0.28, ratio)));
    }
    function up() {
      dragging.current = false;
    }
    window.addEventListener("pointermove", move);
    window.addEventListener("pointerup", up);
    return () => {
      window.removeEventListener("pointermove", move);
      window.removeEventListener("pointerup", up);
    };
  }, [onWidth]);

  return (
    <aside
      className={`pane relative flex min-h-0 w-full flex-col border-l border-line ${full ? "lg:w-full lg:border-l-0" : "lg:w-[var(--viewer-w)]"}`}
      style={{ ["--viewer-w" as string]: `${Math.round(width * 100)}%` }}
    >
      <button
        type="button"
        aria-label="Kéo để đổi độ rộng trình xem"
        className={`absolute inset-y-0 left-0 z-[var(--z-header)] hidden w-2 cursor-col-resize hover:bg-foreground ${full ? "" : "lg:block"}`}
        onPointerDown={() => {
          dragging.current = true;
        }}
        onKeyDown={(e) => {
          if (e.key === "ArrowLeft") onWidth(Math.min(0.7, width + 0.02));
          if (e.key === "ArrowRight") onWidth(Math.max(0.28, width - 0.02));
        }}
      />
      <ViewerScreen
        referenceDate={referenceDate}
        status={status}
        conversationId={conversationId}
        deleteFailure={deleteFailure}
        onClose={onClose}
        onBack={onBack}
        onDeleteStarted={onDeleteStarted}
      />
    </aside>
  );
}
