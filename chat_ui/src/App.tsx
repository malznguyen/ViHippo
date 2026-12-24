import { useCallback, useEffect, useRef, useState } from "react";
import { useLocation, useNavigate, useSearchParams } from "react-router-dom";
import {
  createConversation,
  deleteConversation,
  getJob,
  getStatus,
  listConversations,
  renameConversation,
} from "./api";
import { Toast } from "./components/Toast";
import { documentHref } from "./format";
import { Shell } from "./layout/Shell";
import { readViewerWidth, ViewerPane } from "./layout/ViewerPane";
import { emptyDeleteQueue, failDelete, finishDelete, startDelete, undoDelete as undoQueue } from "./lib/deleteQueue";
import { ChatScreen } from "./screens/ChatScreen";
import { DocumentsScreen } from "./screens/DocumentsScreen";
import { UploadScreen } from "./screens/UploadScreen";
import { applyTheme, readTheme, type ThemeChoice } from "./theme";
import type { ConversationSummary, DocumentSummary, Source, StatusPayload } from "./types";

const LAST_CONV = "vihippo-last-conv";

function conversationIdFromPath(pathname: string): string | null {
  if (!pathname.startsWith("/c/")) return null;
  return pathname.slice(3) || null;
}

export default function App() {
  const location = useLocation();
  const navigate = useNavigate();
  const [params] = useSearchParams();
  const [status, setStatus] = useState<StatusPayload | null>(null);
  const [conversations, setConversations] = useState<ConversationSummary[]>([]);
  const [theme, setTheme] = useState<ThemeChoice>(() => readTheme());
  const [drawerOpen, setDrawerOpen] = useState(false);
  const [viewerWidth, setViewerWidth] = useState(() => readViewerWidth());
  const [lastConvId, setLastConvId] = useState<string | null>(() => sessionStorage.getItem(LAST_CONV));
  const [toast, setToast] = useState<{ id: string; title: string } | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const lastCite = useRef<HTMLButtonElement | null>(null);
  const [deleteFailure, setDeleteFailure] = useState<string | null>(null);
  const [docsReload, setDocsReload] = useState(0);
  const chatScroll = useRef(0);
  const deleteTimer = useRef<number | null>(null);
  const queueRef = useRef(emptyDeleteQueue());
  const hiddenId = toast?.id ?? null;

  const refreshConversations = useCallback(async () => {
    setConversations(await listConversations());
  }, []);

  useEffect(() => {
    getStatus().then(setStatus).catch(() => setStatus(null));
    refreshConversations().catch(() => undefined);
  }, [refreshConversations]);

  useEffect(() => {
    if (status?.engine !== "indexing" || status.job_kind === "delete") return;
    const handle = window.setInterval(() => {
      getStatus().then(setStatus).catch(() => undefined);
    }, 2000);
    return () => window.clearInterval(handle);
  }, [status?.engine, status?.job_kind]);

  useEffect(() => {
    if (!notice) return;
    const handle = window.setTimeout(() => setNotice(null), 4000);
    return () => window.clearTimeout(handle);
  }, [notice]);

  useEffect(() => {
    applyTheme(theme);
    const mq = window.matchMedia("(prefers-color-scheme: dark)");
    const onChange = () => {
      if (readTheme() === "system") applyTheme("system");
    };
    mq.addEventListener("change", onChange);
    return () => mq.removeEventListener("change", onChange);
  }, [theme]);

  useEffect(() => {
    const id = conversationIdFromPath(location.pathname);
    if (id) {
      setLastConvId(id);
      sessionStorage.setItem(LAST_CONV, id);
    }
  }, [location.pathname]);

  const viewingDoc = location.pathname === "/documents/view";
  const fromList = params.get("from") === "list";
  const listingDocs = location.pathname === "/documents" || (viewingDoc && fromList);
  const uploading = location.pathname === "/uploads/new" || location.pathname.startsWith("/uploads/");
  const uploadId = location.pathname.startsWith("/uploads/") && location.pathname !== "/uploads/new"
    ? decodeURIComponent(location.pathname.slice("/uploads/".length))
    : null;
  const fullViewer = viewingDoc && params.get("full") === "1";
  const chatId = conversationIdFromPath(location.pathname) ?? (viewingDoc && !fromList ? lastConvId : null);
  const current = conversations.find((item) => item.id === chatId);
  const currentPid = viewingDoc ? params.get("pid") : null;
  const visibleConversations = conversations.filter((item) => item.id !== hiddenId);
  useEffect(() => setDeleteFailure(null), [location.pathname, params.get("id")]);
  const deleteId = status?.job_kind === "delete" ? status.job_id : null;

  useEffect(() => {
    if (!deleteId) return;
    let stopped = false;
    let timer: number;
    async function poll(id: string) {
      const job = await getJob(id).catch(() => null);
      if (stopped) return;
      if (!job || job.status === "running" || job.status === "pending") {
        if (job) setStatus((prev) => prev && { ...prev, job_progress: job.progress });
        timer = window.setTimeout(() => void poll(id), 800);
        return;
      }
      const next = await getStatus().catch(() => null);
      if (stopped) return;
      setStatus(next);
      if (job.status === "succeeded") {
        setNotice("Đã xóa văn bản");
        setDocsReload((n) => n + 1);
        if (viewingDoc) navigate("/documents");
      } else {
        const reason = job.error || "Xóa văn bản chưa xong.";
        const message = reason.includes("vẫn còn") ? reason : `${reason} Văn bản vẫn còn trong kho.`;
        if (viewingDoc) setDeleteFailure(message);
        else setNotice(message);
      }
    }
    timer = window.setTimeout(() => void poll(deleteId), 800);
    return () => {
      stopped = true;
      window.clearTimeout(timer);
    };
  }, [deleteId, navigate, viewingDoc]);

  function openCitation(src: Source, button: HTMLButtonElement) {
    lastCite.current = button;
    chatScroll.current = document.getElementById("chat-scroll")?.scrollTop ?? 0;
    navigate(documentHref(src.doc_id, src.pid));
  }

  function openDocument(doc: DocumentSummary) {
    const next = new URLSearchParams(params);
    next.set("id", doc.id);
    next.set("from", "list");
    next.delete("pid");
    next.delete("full");
    navigate(`/documents/view?${next.toString()}`);
  }

  function closeViewer() {
    if (fromList) {
      const next = new URLSearchParams(params);
      next.delete("id");
      next.delete("pid");
      next.delete("from");
      next.delete("full");
      navigate(`/documents?${next.toString()}`);
      return;
    }
    if (lastConvId) navigate(`/c/${lastConvId}`);
    else navigate("/");
    requestAnimationFrame(() => {
      const el = document.getElementById("chat-scroll");
      if (el) el.scrollTop = chatScroll.current;
      lastCite.current?.focus();
    });
  }

  async function actuallyDelete(id: string) {
    try {
      await deleteConversation(id);
      queueRef.current = finishDelete(queueRef.current, id);
      await refreshConversations();
    } catch {
      queueRef.current = failDelete(queueRef.current, id);
      setToast((currentToast) => (currentToast?.id === id ? null : currentToast));
      setNotice("Không xóa được cuộc trò chuyện.");
      await refreshConversations();
    }
  }

  function scheduleDelete(id: string) {
    const conv = conversations.find((item) => item.id === id);
    if (!conv) return;
    if (deleteTimer.current) window.clearTimeout(deleteTimer.current);
    const started = startDelete(queueRef.current, { id, title: conv.title });
    queueRef.current = started.queue;
    if (started.flushId) void actuallyDelete(started.flushId);
    setToast({ id, title: conv.title });
    setNotice(null);
    if (location.pathname === `/c/${id}`) navigate("/");
    deleteTimer.current = window.setTimeout(() => {
      void actuallyDelete(id).then(() => setToast((currentToast) => (currentToast?.id === id ? null : currentToast)));
    }, 6000);
  }

  function undoDelete() {
    if (deleteTimer.current) window.clearTimeout(deleteTimer.current);
    const undone = undoQueue(queueRef.current);
    queueRef.current = undone.queue;
    setToast(null);
    if (undone.restoreId) navigate(`/c/${undone.restoreId}`);
  }

  const header = uploading ? "Tải lên" : listingDocs ? "Văn bản" : current?.title || "Hỏi kho văn bản";

  return (
    <>
      <Shell
        conversations={visibleConversations}
        fake={Boolean(status?.fake)}
        theme={theme}
        documentCount={status?.document_count ?? 0}
        drawerOpen={drawerOpen}
        header={header}
        wide={listingDocs || uploading}
        plain={!listingDocs && !uploading}
        fullViewer={fullViewer}
        activeChatId={chatId}
        listingDocs={listingDocs}
        onTheme={(next) => {
          setTheme(next);
          applyTheme(next);
        }}
        onNew={() => {
          setDrawerOpen(false);
          navigate("/");
        }}
        onDrawer={setDrawerOpen}
        onRename={async (id, title) => {
          if (!title.trim()) return;
          await renameConversation(id, title.trim());
          await refreshConversations();
        }}
        onDelete={scheduleDelete}
        viewer={
          viewingDoc ? (
            <ViewerPane
              width={viewerWidth}
              full={fullViewer}
              onWidth={setViewerWidth}
              referenceDate={status?.reference_date ?? ""}
              status={status}
              conversationId={chatId}
              deleteFailure={deleteFailure}
              onClose={closeViewer}
              onBack={closeViewer}
              onDeleteStarted={(job) => {
                setDeleteFailure(null);
                setStatus((prev) => ({
                  reference_date: "", document_count: 0, fake: false, ...prev,
                  engine: "indexing", job_kind: "delete", job_id: job.id, upload_id: job.upload_id,
                  job_progress: job.progress,
                }));
              }}
            />
          ) : null
        }
      >
        {listingDocs ? <DocumentsScreen referenceDate={status?.reference_date ?? ""} key={docsReload} onOpen={openDocument} /> : null}
        {uploading ? <UploadScreen uploadId={uploadId} /> : null}
        <div className={listingDocs || uploading ? "hidden" : "flex min-h-0 flex-1 flex-col"}>
          <ChatScreen
            conversationId={listingDocs ? lastConvId : chatId}
            active={!listingDocs}
            status={status}
            currentPid={currentPid}
            onCreated={async () => {
              const conv = await createConversation();
              await refreshConversations();
              return conv.id;
            }}
            onOpenCitation={openCitation}
            onSettled={() => {
              refreshConversations().catch(() => undefined);
              getStatus().then(setStatus).catch(() => undefined);
            }}
          />
        </div>
      </Shell>
      {toast ? <Toast message="Đã xóa cuộc trò chuyện" action="Hoàn tác" onAction={undoDelete} /> : null}
      {notice ? <Toast message={notice} /> : null}
    </>
  );
}
