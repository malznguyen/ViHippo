import { useMemo } from "react";
import { lineOverlaps, splitRaw, type DocLine } from "../lib/document";
import { cn } from "../lib/cn";
import type { DocumentDetail, PassageInfo } from "../types";

export function locatePassage(doc: DocumentDetail | null, pid: string | null): { found: boolean; start: number; end: number; passage?: PassageInfo } {
  if (!doc || !pid) return { found: false, start: 0, end: 0 };
  const passage = doc.passages.find((p) => p.pid === pid);
  if (!passage) return { found: false, start: 0, end: 0 };
  const raw = doc.raw;
  const { char_start: start, char_end: end } = passage;
  if (start >= 0 && end > start && end <= raw.length) {
    return { found: true, start, end, passage };
  }
  const idx = raw.indexOf(passage.text);
  if (idx >= 0) return { found: true, start: idx, end: idx + passage.text.length, passage };
  return { found: false, start: 0, end: 0, passage };
}

export function ViewerBody({
  doc,
  hit,
  onReplace,
}: {
  doc: DocumentDetail;
  hit: { found: boolean; start: number; end: number; passage?: PassageInfo };
  onReplace: (pid: string) => void;
}) {
  const lines = useMemo(() => splitRaw(doc.raw), [doc.raw]);
  const blocks = useMemo(() => groupHits(lines, hit), [lines, hit]);

  return (
    <div className="max-w-[68ch] text-doc">
      {blocks.map((block, i) =>
        block.hit ? (
          <div key={`hit-${i}`}>
            <div className="passage-hit px-3 py-2">
              {block.lines.map((line) => (
                <DocLineView key={line.start} line={line} />
              ))}
            </div>
            {hit.passage && (hit.passage.status === "amended" || hit.passage.superseded_by) ? (
              <p className="mt-2 px-3 text-ui">
                Đoạn đã bị sửa đổi.{" "}
                {hit.passage.superseded_by ? (
                  <button type="button" className="underline" onClick={() => onReplace(hit.passage!.superseded_by!)}>
                    Xem đoạn thay thế
                  </button>
                ) : null}
              </p>
            ) : null}
          </div>
        ) : (
          <div key={`blk-${i}`}>
            {block.lines.map((line) => (
              <DocLineView key={line.start} line={line} />
            ))}
          </div>
        ),
      )}
    </div>
  );
}

function groupHits(lines: DocLine[], hit: { found: boolean; start: number; end: number }) {
  const blocks: { hit: boolean; lines: DocLine[] }[] = [];
  for (const line of lines) {
    const isHit = hit.found && lineOverlaps(line, hit.start, hit.end);
    const last = blocks[blocks.length - 1];
    if (last && last.hit === isHit) last.lines.push(line);
    else blocks.push({ hit: isHit, lines: [line] });
  }
  return blocks;
}

function DocLineView({ line }: { line: DocLine }) {
  const text = line.text.replace(/\n$/, "");
  if (line.kind === "blank") return <div className="h-2" />;
  if (line.kind === "dieu") {
    const dieu = text.match(/^Điều (\d+)/)?.[1];
    return (
      <p data-dieu={dieu} className="mt-8 text-answer font-medium tracking-tight">
        {text}
      </p>
    );
  }
  if (line.kind === "khoan") {
    const match = text.match(/^(\d+\.)\s+(.*)$/);
    return (
      <p className="mt-2 grid grid-cols-[24px_1fr] gap-x-2">
        <span className="text-right font-medium tabular">{match?.[1] ?? ""}</span>
        <span>{match?.[2] ?? text}</span>
      </p>
    );
  }
  if (line.kind === "bullet") {
    return <p className="mt-2 pl-8">{text}</p>;
  }
  if (line.kind === "header") {
    return <p className="text-meta text-muted-foreground">{text}</p>;
  }
  return <p className={cn("mt-2 text-pretty")}>{text}</p>;
}
