import { Search, X } from "lucide-react";
import { useEffect, useMemo, useRef, useState } from "react";
import { useNavigate, useSearchParams } from "react-router-dom";
import { listDocuments, listSchools, uploadFile } from "../api";
import { Button } from "../components/Button";
import { SchoolPicker } from "../components/SchoolPicker";
import { SegmentedControl } from "../components/SegmentedControl";
import { StatusMark } from "../components/StatusMark";
import { formatDate } from "../format";
import type { DocumentSummary, School } from "../types";

const SCROLL_KEY = "vihippo-docs-scroll";
const STATUS_OPTIONS = [
  { id: "", label: "Mọi trạng thái" },
  { id: "valid", label: "Còn hiệu lực" },
  { id: "expired", label: "Hết hiệu lực" },
  { id: "not_yet", label: "Chưa hiệu lực" },
];

export function DocumentsScreen({
  referenceDate,
  onOpen,
}: {
  referenceDate: string;
  onOpen: (doc: DocumentSummary) => void;
}) {
  const [params, setParams] = useSearchParams();
  const q = params.get("q") ?? "";
  const status = params.get("status") ?? "";
  const source = params.get("source") ?? "";
  const school = params.get("school") ?? "";
  const [items, setItems] = useState<DocumentSummary[]>([]);
  const [schools, setSchools] = useState<School[]>([]);
  const [hasUploads, setHasUploads] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [reload, setReload] = useState(0);
  const [dragging, setDragging] = useState(false);
  const [uploadError, setUploadError] = useState<string | null>(null);
  const scroller = useRef<HTMLDivElement>(null);
  const navigate = useNavigate();
  const fileRef = useRef<HTMLInputElement>(null);

  async function sendFile(file: File) {
    setUploadError(null);
    try {
      const record = await uploadFile(file);
      navigate(`/uploads/${record.id}`);
    } catch (err) {
      setUploadError(err instanceof Error ? err.message : "Không tải được tệp.");
    }
  }

  function patch(next: Record<string, string>) {
    const copy = new URLSearchParams(params);
    for (const [key, value] of Object.entries(next)) {
      if (value) copy.set(key, value);
      else copy.delete(key);
    }
    setParams(copy, { replace: true });
  }

  useEffect(() => {
    listSchools().then(setSchools).catch(() => undefined);
    listDocuments({})
      .then((all) => setHasUploads(all.some((doc) => doc.source === "upload")))
      .catch(() => undefined);
  }, []);

  useEffect(() => {
    const handle = window.setTimeout(() => {
      setLoading(true);
      setError(null);
      listDocuments({ q, status, source, school })
        .then(setItems)
        .catch((err: Error) => setError(err.message))
        .finally(() => setLoading(false));
    }, 150);
    return () => window.clearTimeout(handle);
  }, [q, status, source, school, reload]);

  useEffect(() => {
    const el = scroller.current;
    if (!el) return;
    const saved = Number(sessionStorage.getItem(SCROLL_KEY) || "0");
    el.scrollTop = saved;
    const onScroll = () => sessionStorage.setItem(SCROLL_KEY, String(el.scrollTop));
    el.addEventListener("scroll", onScroll);
    return () => el.removeEventListener("scroll", onScroll);
  }, [items.length]);

  const groups = useMemo(() => groupByYear(items), [items]);
  const filtered = Boolean(q || status || source || school);

  return (
    <div
      className="flex min-h-0 flex-1 flex-col"
      onDragOver={(event) => {
        event.preventDefault();
        setDragging(true);
      }}
      onDragLeave={() => setDragging(false)}
      onDrop={(event) => {
        event.preventDefault();
        setDragging(false);
        const file = event.dataTransfer.files[0];
        if (file) void sendFile(file);
      }}
    >
      <div className="screen-line-top screen-line-bottom px-4 py-6">
        <div className="flex items-baseline justify-between gap-3">
          <div className="flex items-baseline gap-3">
            <h1 className="text-page font-medium tracking-tight">Văn bản</h1>
            <span className="font-mono text-meta tabular text-muted-foreground">{loading ? "—" : items.length}</span>
          </div>
          <Button variant="solid" onClick={() => fileRef.current?.click()}>
            Tải lên
          </Button>
          <input
            ref={fileRef}
            type="file"
            accept=".pdf,.docx,application/pdf,application/vnd.openxmlformats-officedocument.wordprocessingml.document"
            className="sr-only"
            onChange={(event) => {
              const file = event.target.files?.[0];
              event.target.value = "";
              if (file) void sendFile(file);
            }}
          />
        </div>
      </div>
      {dragging ? <p className="screen-line-bottom px-4 py-3 text-ui">Thả tệp PDF hoặc DOCX vào đây</p> : null}
      {uploadError ? <p className="screen-line-bottom px-4 py-3 text-ui text-destructive">{uploadError}</p> : null}
      <p className="screen-line-bottom px-4 py-3 text-ui text-muted-foreground">Hiệu lực tính đến {formatDate(referenceDate) || "—"}</p>
      <div className="screen-line-bottom flex flex-wrap items-center gap-3 px-4 py-3">
        <label className="relative min-w-0 flex-[1_1_16rem]">
          <span className="sr-only">Tìm văn bản</span>
          <Search className="pointer-events-none absolute top-1/2 left-3 size-4 -translate-y-1/2 text-muted-foreground" strokeWidth={2} />
          <input
            value={q}
            onChange={(e) => patch({ q: e.target.value })}
            placeholder="Tìm theo số hiệu hoặc trích yếu"
            className="h-9 w-full rounded-lg border border-input bg-background pr-9 pl-9 text-ui outline-none focus:border-foreground"
          />
          {q ? (
            <button
              type="button"
              aria-label="Xóa từ khóa"
              className="absolute top-1/2 right-1 flex size-8 -translate-y-1/2 items-center justify-center rounded-lg hover:bg-accent-muted"
              onClick={() => patch({ q: "" })}
            >
              <X className="size-4" strokeWidth={2} />
            </button>
          ) : null}
        </label>
        <SchoolPicker schools={schools} value={school} onChange={(value) => patch({ school: value })} />
        <SegmentedControl label="Lọc trạng thái" value={status} onChange={(value) => patch({ status: value })} options={STATUS_OPTIONS} />
        {hasUploads ? (
          <SegmentedControl
            label="Lọc nguồn"
            value={source}
            onChange={(value) => patch({ source: value })}
            options={[
              { id: "", label: "Mọi nguồn" },
              { id: "corpus", label: "Kho gốc" },
              { id: "upload", label: "Tải lên" },
            ]}
          />
        ) : null}
      </div>
      <div id="docs-scroll" ref={scroller} className="@container min-h-0 flex-1 overflow-y-auto">
        {loading ? (
          <div className="space-y-0" aria-hidden>
            {Array.from({ length: 8 }).map((_, i) => (
              <div key={i} className="screen-line-bottom grid gap-2 px-4 py-3 @min-[52rem]:grid-cols-[176px_1fr_96px_140px]">
                <div className="h-4 w-28 rounded-md bg-muted" />
                <div className="h-4 w-full rounded-md bg-muted" />
                <div className="h-4 w-16 rounded-md bg-muted" />
                <div className="h-4 w-20 rounded-md bg-muted" />
              </div>
            ))}
          </div>
        ) : error ? (
          <div className="px-4 py-6">
            <p className="text-ui text-destructive">{error}</p>
            <Button variant="outline" className="mt-3" onClick={() => setReload((n) => n + 1)}>
              Thử lại
            </Button>
          </div>
        ) : !items.length ? (
          <div className="px-4 py-6">
            <p className="text-ui">Không có văn bản khớp với {q || "bộ lọc hiện tại"}.</p>
            {filtered ? (
              <Button variant="outline" className="mt-3" onClick={() => patch({ q: "", status: "", source: "", school: "" })}>
                Xóa bộ lọc
              </Button>
            ) : null}
          </div>
        ) : (
          groups.map((group) => (
            <section key={group.year}>
              <h2 className="screen-line-bottom sticky top-0 z-[var(--z-header)] bg-background px-4 py-2 font-mono text-meta tabular text-muted-foreground">
                {group.year}
              </h2>
              {group.items.map((doc) => (
                <button
                  key={doc.id}
                  type="button"
                  className="screen-line-bottom grid w-full gap-1 px-4 py-3 text-left transition-colors duration-150 hover:bg-accent-muted @min-[52rem]:grid-cols-[176px_minmax(0,1fr)_96px_148px] @min-[52rem]:items-start @min-[52rem]:gap-3"
                  onClick={() => onOpen(doc)}
                >
                  <span className="flex min-w-0 items-center gap-3 @min-[52rem]:contents">
                    <span className="shrink-0 font-mono text-meta tabular">{doc.so || "—"}</span>
                    <span className="font-mono text-meta tabular text-muted-foreground @min-[52rem]:order-3">{formatDate(doc.ngay_ban_hanh) || "—"}</span>
                    <span className="@min-[52rem]:order-4">
                      <StatusMark status={doc.status} />
                    </span>
                  </span>
                  <span className="line-clamp-2 text-ui @min-[52rem]:order-2">{doc.trich_yeu}</span>
                </button>
              ))}
            </section>
          ))
        )}
      </div>
    </div>
  );
}

function groupByYear(items: DocumentSummary[]) {
  const map = new Map<string, DocumentSummary[]>();
  for (const item of items) {
    const year = item.ngay_ban_hanh?.slice(0, 4) || "Không rõ năm";
    const list = map.get(year) ?? [];
    list.push(item);
    map.set(year, list);
  }
  return [...map.entries()].map(([year, groupItems]) => ({ year, items: groupItems }));
}
