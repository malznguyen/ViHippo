import { useEffect, useMemo, useRef, useState } from "react";
import { useNavigate, useSearchParams } from "react-router-dom";
import { getConversation, getDeletePreview, getDocument, startDelete } from "../api";
import { Button } from "../components/Button";
import { StatusMark } from "../components/StatusMark";
import { formatDate } from "../format";
import { groupRelations, relationPhrase } from "../lib/relations";
import { STATUS_LABELS, type DeletePreview, type DocumentDetail, type Source, type StatusPayload, type UploadJob } from "../types";
import { locatePassage, ViewerBody } from "./ViewerBody";
import { Meta, TocMinimap, ViewerHeader } from "./ViewerChrome";

export function ViewerScreen({
  referenceDate,
  status,
  conversationId,
  deleteFailure,
  onClose,
  onBack,
  onDeleteStarted,
}: {
  referenceDate: string;
  status?: StatusPayload | null;
  conversationId: string | null;
  deleteFailure: string | null;
  onClose: () => void;
  onBack?: () => void;
  onDeleteStarted: (job: UploadJob) => void;
}) {
  const [params] = useSearchParams();
  const docId = params.get("id") ?? "";
  const pid = params.get("pid");
  const full = params.get("full") === "1";
  const [doc, setDoc] = useState<DocumentDetail | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [deletedSource, setDeletedSource] = useState<Source | null>(null);
  const [confirmOpen, setConfirmOpen] = useState(false);
  const [preview, setPreview] = useState<DeletePreview | null>(null);
  const [deleteError, setDeleteError] = useState<string | null>(null);
  const [starting, setStarting] = useState(false);
  const deleting = starting || status?.job_kind === "delete";
  const deleteButton = useRef<HTMLButtonElement>(null);
  const keepButton = useRef<HTMLButtonElement>(null);
  const dialogRef = useRef<HTMLDivElement>(null);
  const [tocOpen, setTocOpen] = useState(false);
  const [stuck, setStuck] = useState(false);
  const [activeDieu, setActiveDieu] = useState<number | null>(null);
  const [showAllRel, setShowAllRel] = useState(false);
  const [reload, setReload] = useState(0);
  const scroller = useRef<HTMLDivElement>(null);
  const titleRef = useRef<HTMLHeadingElement>(null);
  const rootRef = useRef<HTMLDivElement>(null);
  const navigate = useNavigate();

  function href(nextId: string, nextPid?: string | null) {
    const next = new URLSearchParams(params);
    next.set("id", nextId);
    if (nextPid) next.set("pid", nextPid);
    else next.delete("pid");
    return `/documents/view?${next.toString()}`;
  }

  useEffect(() => {
    if (!docId) return;
    setDoc(null);
    setError(null);
    setDeletedSource(null);
    setConfirmOpen(false);
    setDeleteError(null);
    let stopped = false;
    getDocument(docId)
      .then(async (item) => {
        if (stopped) return;
        if (item) return setDoc(item);
        if (conversationId && pid) {
          const conv = await getConversation(conversationId);
          if (stopped) return;
          for (const message of conv.messages) {
            if (message.role !== "assistant") continue;
            const source = message.sources.find((src) => src.doc_id === docId && src.pid === pid);
            if (source) return setDeletedSource(source);
          }
        }
        setError("Không tìm thấy văn bản.");
      })
      .catch((err: Error) => {
        if (!stopped) setError(err.message);
      });
    return () => { stopped = true; };
  }, [docId, pid, conversationId, reload]);

  useEffect(() => {
    if (!confirmOpen) return;
    keepButton.current?.focus();
    function onKey(event: KeyboardEvent) {
      if (event.key === "Escape") {
        closeConfirm();
        return;
      }
      if (event.key !== "Tab") return;
      const root = dialogRef.current;
      if (!root) return;
      const focusable = [...root.querySelectorAll<HTMLElement>("button, [href], input, select, textarea, [tabindex]:not([tabindex='-1'])")].filter(
        (el) => !el.hasAttribute("disabled"),
      );
      if (!focusable.length) return;
      const first = focusable[0];
      const last = focusable[focusable.length - 1];
      if (event.shiftKey && document.activeElement === first) {
        event.preventDefault();
        last.focus();
      } else if (!event.shiftKey && document.activeElement === last) {
        event.preventDefault();
        first.focus();
      }
    }
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [confirmOpen]);

  function closeConfirm() {
    setConfirmOpen(false);
    deleteButton.current?.focus();
  }

  async function openConfirm() {
    setDeleteError(null);
    try {
      setPreview(await getDeletePreview(docId));
      setConfirmOpen(true);
    } catch (err) {
      setDeleteError(err instanceof Error ? err.message : "Không xem trước được việc xóa.");
    }
  }

  async function confirmDelete() {
    setConfirmOpen(false);
    setDeleteError(null);
    setStarting(true);
    try {
      onDeleteStarted(await startDelete(docId));
    } catch (err) {
      setDeleteError(err instanceof Error ? err.message : "Không xóa được văn bản.");
      deleteButton.current?.focus();
    } finally {
      setStarting(false);
    }
  }

  const hit = useMemo(() => locatePassage(doc, pid), [doc, pid]);
  const relations = useMemo(() => (doc ? groupRelations(doc.relations) : []), [doc]);
  const toc = useMemo(() => {
    if (!doc) return [];
    const seen = new Set<number>();
    return doc.passages.flatMap((p) => {
      if (p.dieu == null || seen.has(p.dieu)) return [];
      seen.add(p.dieu);
      const title = p.dieu_title && p.dieu_title !== `Điều ${p.dieu}` ? p.dieu_title : "";
      return [{ dieu: p.dieu, pid: p.pid, title }];
    });
  }, [doc]);

  useEffect(() => {
    if (!doc) return;
    rootRef.current?.focus();
    if (hit.found) scroller.current?.querySelector(".passage-hit")?.scrollIntoView({ block: "center" });
  }, [doc, hit]);

  useEffect(() => {
    const el = scroller.current;
    if (!el) return;
    const onScroll = () => {
      const titleBottom = titleRef.current?.getBoundingClientRect().bottom ?? 0;
      setStuck(titleBottom < 60);
      const headings = [...el.querySelectorAll("[data-dieu]")];
      let current: number | null = null;
      for (const node of headings) {
        if (node.getBoundingClientRect().top < 120) current = Number((node as HTMLElement).dataset.dieu);
      }
      setActiveDieu(current);
    };
    el.addEventListener("scroll", onScroll);
    return () => el.removeEventListener("scroll", onScroll);
  }, [doc]);

  function toggleFull() {
    const next = new URLSearchParams(params);
    if (full) next.delete("full");
    else next.set("full", "1");
    navigate(`/documents/view?${next.toString()}`);
  }

  return (
    <div ref={rootRef} tabIndex={-1} className="flex min-h-0 flex-1 flex-col outline-none">
      <ViewerHeader
        so={doc?.so || ""}
        abstract={doc?.trich_yeu ?? ""}
        stuck={stuck}
        tocOpen={tocOpen}
        toc={toc}
        full={full}
        onBack={onBack}
        onClose={onClose}
        onToggleToc={() => setTocOpen((v) => !v)}
        onCloseToc={() => setTocOpen(false)}
        onToggleFull={toggleFull}
        onPickToc={(nextPid) => {
          setTocOpen(false);
          navigate(href(docId, nextPid));
        }}
      />
      {deletedSource ? (
        <div className="p-4">
          <p className="text-ui">Văn bản này đã bị xóa khỏi kho.</p>
          <p className="mt-3 text-ui text-muted-foreground">{deletedSource.citation}</p>
          <p className="mt-2 text-answer">{deletedSource.text}</p>
        </div>
      ) : error ? (
        <div className="p-4">
          <p className="text-ui text-destructive">{error}</p>
          <Button variant="outline" className="mt-3" onClick={() => setReload((n) => n + 1)}>
            Thử lại
          </Button>
        </div>
      ) : !doc ? (
        <div className="space-y-3 p-4" aria-hidden>
          <div className="h-6 w-2/3 rounded-md bg-muted" />
          <div className="grid grid-cols-2 gap-px bg-line">
            <div className="h-16 bg-background" />
            <div className="h-16 bg-background" />
            <div className="h-16 bg-background" />
            <div className="h-16 bg-background" />
          </div>
          <div className="h-40 rounded-md bg-muted" />
        </div>
      ) : (
        <div className="relative flex min-h-0 flex-1">
          <div ref={scroller} className="min-h-0 flex-1 overflow-y-auto px-4 py-4">
            <div className={full ? "mx-auto max-w-[68ch]" : undefined}>
              <h2 ref={titleRef} className="text-question font-medium tracking-tight text-balance">
                {doc.trich_yeu}
              </h2>
              <p className="mt-1 text-ui text-muted-foreground">{doc.unit ? `${doc.unit}, ${doc.school}` : doc.school}</p>
              <dl className="mt-4 grid grid-cols-2 border border-line">
                <Meta label="Ban hành" value={formatDate(doc.ngay_ban_hanh) || "—"} />
                <Meta label="Hiệu lực từ" value={formatDate(doc.hieu_luc) || "—"} />
                <div className="border-t border-line px-4 py-3">
                  <dt className="text-meta text-muted-foreground">Trạng thái</dt>
                  <dd className="mt-1">
                    <StatusMark status={doc.status} />
                  </dd>
                </div>
                <Meta label="Tính đến ngày" value={formatDate(referenceDate || doc.reference_date) || "—"} top />
              </dl>
              {relations.length ? (
                <ul className="mt-4">
                  {(showAllRel ? relations : relations.slice(0, 4)).map((rel) => (
                    <li key={rel.key} className="screen-line-bottom py-2 text-ui">
                      {rel.external ? (
                        relationPhrase(rel)
                      ) : (
                        <button type="button" className="text-left hover:underline" onClick={() => navigate(href(rel.doc_id, rel.pid))}>
                          {relationPhrase(rel)}
                        </button>
                      )}
                    </li>
                  ))}
                  {relations.length > 4 ? (
                    <li>
                      <button type="button" className="py-2 text-ui text-muted-foreground" onClick={() => setShowAllRel((v) => !v)}>
                        {showAllRel ? "Thu gọn" : `Thêm ${relations.length - 4} quan hệ`}
                      </button>
                    </li>
                  ) : null}
                </ul>
              ) : null}
              {pid && !hit.found ? <p className="mt-3 text-ui">Không định vị được đoạn này</p> : null}
              {doc.source === "upload" ? (
                <div className="mt-4">
                  <Button ref={deleteButton} variant="outline" onClick={() => void openConfirm()} disabled={deleting || status?.engine === "indexing"}>
                    Xóa văn bản
                  </Button>
                  {deleting ? (
                    <p className="mt-2 text-ui text-muted-foreground">Đang xóa: {status?.job_progress?.label || "sao chép"}</p>
                  ) : null}
                  {deleteError || deleteFailure ? (
                    <div className="mt-2">
                      <p className="text-ui text-destructive">{deleteError || deleteFailure}</p>
                      <Button variant="outline" className="mt-2" onClick={() => void openConfirm()}>
                        Thử lại
                      </Button>
                    </div>
                  ) : null}
                </div>
              ) : null}
              {confirmOpen && preview ? (
                <div className="fixed inset-0 z-[var(--z-popover)] flex items-center justify-center bg-black/30 p-4" role="presentation">
                  <div
                    ref={dialogRef}
                    role="dialog"
                    aria-modal="true"
                    aria-labelledby="delete-title"
                    className="flex max-h-[min(100dvh-2rem,40rem)] w-full max-w-md flex-col rounded-xl border border-border bg-popover p-4 shadow-lg"
                  >
                    <h3 id="delete-title" className="shrink-0 text-ui font-medium">Xóa văn bản</h3>
                    <div className="mt-3 min-h-0 flex-1 overflow-y-auto">
                      <ul>
                        {preview.documents.map((item) => (
                          <li key={item.id} className="text-ui">{item.short || item.trich_yeu}</li>
                        ))}
                      </ul>
                      <p className="mt-2 text-ui">{preview.passages} đoạn</p>
                      {preview.status_changes.length ? (
                        <ul className="mt-2">
                          {preview.status_changes.map((change) => (
                            <li key={change.pid} className="text-ui text-muted-foreground">
                              {change.short || change.doc_id}
                              {change.label ? `, ${change.label}` : ""}: {STATUS_LABELS[change.before] || change.before} → {STATUS_LABELS[change.after] || change.after}
                            </li>
                          ))}
                        </ul>
                      ) : null}
                      <p className="mt-3 text-ui">Không hoàn tác được. Muốn dùng lại thì phải tải lên và trả chi phí lập chỉ mục lần nữa. Câu trả lời cũ vẫn giữ đoạn đã trích.</p>
                    </div>
                    <div className="mt-4 flex shrink-0 justify-end gap-2">
                      <Button ref={keepButton} variant="outline" onClick={closeConfirm}>Giữ lại</Button>
                      <Button variant="outline" onClick={() => void confirmDelete()}>Xóa văn bản</Button>
                    </div>
                  </div>
                </div>
              ) : null}
              <div className="mt-6">
                <ViewerBody
                  doc={doc}
                  hit={hit}
                  onReplace={(next) => {
                    const cut = next.lastIndexOf("#");
                    if (cut > 0) navigate(href(next.slice(0, cut), next));
                  }}
                />
              </div>
            </div>
          </div>
          {full ? null : <TocMinimap items={toc} active={activeDieu} />}
        </div>
      )}
    </div>
  );
}
