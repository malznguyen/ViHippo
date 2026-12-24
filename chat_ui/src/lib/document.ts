export type LineKind = "dieu" | "khoan" | "bullet" | "header" | "blank" | "body";

export type DocLine = {
  start: number;
  end: number;
  text: string;
  kind: LineKind;
};

const RE_DIEU = /^Điều \d+\./;
const RE_KHOAN = /^\d+\.\s/;
const RE_BULLET = /^(?:[a-zđ]\)|[-•+➢])\s?/i;
const RE_HEADER = /^(?:CỘNG H[ÒO]A|Độc lập|BỘ |ĐẠI HỌC|TRƯỜNG |ỦY BAN|Số:|QUYẾT ĐỊNH|QUY CHẾ|QUY ĐỊNH|THÔNG BÁO)/i;

export function splitRaw(raw: string): DocLine[] {
  const lines: DocLine[] = [];
  let start = 0;
  for (let i = 0; i < raw.length; i += 1) {
    if (raw[i] === "\n") {
      const text = raw.slice(start, i + 1);
      lines.push({ start, end: i + 1, text, kind: classify(text, lines.length) });
      start = i + 1;
    }
  }
  if (start < raw.length || raw.length === 0) {
    const text = raw.slice(start);
    lines.push({ start, end: raw.length, text, kind: classify(text, lines.length) });
  }
  return lines;
}

export function reconstruct(lines: DocLine[]): string {
  return lines.map((line) => line.text).join("");
}

export function stripSpace(text: string): string {
  return text.replace(/\s+/g, "");
}

function classify(text: string, index: number): LineKind {
  const trimmed = text.replace(/\n$/, "").trim();
  if (!trimmed) return "blank";
  if (RE_DIEU.test(trimmed)) return "dieu";
  if (RE_KHOAN.test(trimmed)) return "khoan";
  if (RE_BULLET.test(trimmed)) return "bullet";
  if (index < 18 && RE_HEADER.test(trimmed)) return "header";
  return "body";
}

export function lineOverlaps(line: DocLine, start: number, end: number): boolean {
  return line.start < end && line.end > start;
}
