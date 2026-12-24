import { useEffect, useRef, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { cancelUpload, getUpload, startIndex, uploadFile } from "../api";
import { Button } from "../components/Button";
import { documentHref, formatDate } from "../format";
import { STATUS_LABELS, type UploadRecord } from "../types";

export function UploadScreen({ uploadId }: { uploadId: string | null }) {
  const navigate = useNavigate();
  const fileRef = useRef<HTMLInputElement>(null);
  const [record, setRecord] = useState<UploadRecord | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [dragging, setDragging] = useState(false);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    if (!uploadId) {
      setRecord(null);
      return;
    }
    let stop = false;
    getUpload(uploadId)
      .then((item) => {
        if (!stop) setRecord(item);
      })
      .catch((err: Error) => {
        if (!stop) setError(err.message);
      });
    return () => {
      stop = true;
    };
  }, [uploadId]);

  useEffect(() => {
    if (!uploadId || !record?.job || !["running", "pending"].includes(record.job.status)) return;
    const handle = window.setInterval(() => {
      getUpload(uploadId)
        .then(setRecord)
        .catch(() => undefined);
    }, 1000);
    return () => window.clearInterval(handle);
  }, [uploadId, record?.job?.status]);

  async function send(file: File) {
    setError(null);
    setBusy(true);
    try {
      const created = await uploadFile(file);
      navigate(`/uploads/${created.id}`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Không tải được tệp.");
    } finally {
      setBusy(false);
    }
  }

  async function confirm(estimate: number) {
    if (!record) return;
    setError(null);
    setBusy(true);
    try {
      await startIndex(record.id, estimate);
      setRecord(await getUpload(record.id));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Không bắt đầu được.");
      getUpload(record.id).then(setRecord).catch(() => undefined);
    } finally {
      setBusy(false);
    }
  }

  const preview = record?.preview;
  const job = record?.job;
  const indexJob = job?.kind === "index" ? job : null;
  const running = indexJob?.status === "running" || indexJob?.status === "pending";
  const failed = indexJob?.status === "failed" || indexJob?.status === "interrupted";
  const needsConfirm = indexJob?.status === "needs_confirmation";
  const succeeded = indexJob?.status === "succeeded";
  const estimate = needsConfirm && indexJob?.revised_usd != null ? indexJob.revised_usd : preview?.estimate_usd;
  const firstDoc = preview?.documents[0];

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
        if (file) void send(file);
      }}
    >
      <div className="screen-line-top screen-line-bottom flex items-baseline justify-between gap-3 px-4 py-6">
        <h1 className="text-page font-medium tracking-tight">Tải lên</h1>
        <Link to="/documents" className="text-ui text-muted-foreground">
          Về danh sách
        </Link>
      </div>
      <div className="min-h-0 flex-1 overflow-y-auto">
        <div className="screen-line-bottom px-4 py-4">
          <button
            type="button"
            className="flex min-h-24 w-full items-center justify-center rounded-lg border border-dashed border-input px-4 py-6 text-ui text-muted-foreground"
            onClick={() => fileRef.current?.click()}
          >
            {dragging ? "Thả tệp vào đây" : "Kéo thả PDF hoặc DOCX, hoặc bấm để chọn"}
          </button>
          <input
            ref={fileRef}
            type="file"
            accept=".pdf,.docx,application/pdf,application/vnd.openxmlformats-officedocument.wordprocessingml.document"
            className="sr-only"
            onChange={(event) => {
              const file = event.target.files?.[0];
              event.target.value = "";
              if (file) void send(file);
            }}
          />
        </div>
        {error ? <p className="screen-line-bottom px-4 py-3 text-ui text-destructive">{error}</p> : null}
        {record ? (
          <p className="screen-line-bottom px-4 py-3 text-ui">
            {record.original_name || "Tệp đã nhận"}
          </p>
        ) : null}
        {preview?.refusal ? (
          <div className="screen-line-bottom px-4 py-3 text-ui">
            <p>{preview.refusal.message}</p>
            <p className="mt-1 text-muted-foreground">{preview.refusal.next}</p>
            {preview.duplicate ? (
              <Link to={`${documentHref(preview.duplicate.doc_id)}&from=list`} className="mt-2 inline-block underline">
                Mở {preview.duplicate.short || preview.duplicate.so || "văn bản đang có"}
              </Link>
            ) : null}
          </div>
        ) : null}
        {preview?.warnings.map((warning) => (
          <p key={warning} className="screen-line-bottom px-4 py-3 text-ui text-muted-foreground">
            {warning}
          </p>
        ))}
        {preview?.documents.map((doc) => (
          <section key={doc.id} className="screen-line-bottom px-4 py-4">
            <h2 className="text-ui font-medium">{doc.short || doc.trich_yeu || doc.loai}</h2>
            <p className="mt-1 text-meta text-muted-foreground">
              {[doc.school, doc.loai, doc.so, formatDate(doc.ngay_ban_hanh), doc.hieu_luc ? `Hiệu lực ${formatDate(doc.hieu_luc)}` : ""]
                .filter(Boolean)
                .join(" · ")}
            </p>
            <p className="mt-1 text-meta">{STATUS_LABELS[doc.status] || doc.status}</p>
            <ul className="mt-3">
              {doc.passages.map((passage) => (
                <li key={passage.pid} className="border-t border-border py-3 first:border-t-0">
                  <p className="text-meta text-muted-foreground">
                    {passage.label} · {STATUS_LABELS[passage.status] || passage.status}
                  </p>
                  <p className="mt-1 text-ui break-words whitespace-pre-wrap">{passage.text}</p>
                </li>
              ))}
            </ul>
          </section>
        ))}
        {preview?.status_changes.length ? (
          <section className="screen-line-bottom px-4 py-4">
            <h2 className="text-ui font-medium">Đoạn cũ đổi trạng thái</h2>
            <ul className="mt-2">
              {preview.status_changes.map((change) => (
                <li key={change.pid} className="py-2 text-ui break-words">
                  {change.label}: {STATUS_LABELS[change.before] || change.before} → {STATUS_LABELS[change.after] || change.after}
                  {change.note ? ` (${change.note})` : ""}
                </li>
              ))}
            </ul>
          </section>
        ) : null}
        {preview?.can_index && job?.kind !== "delete" && !running && !succeeded && record?.status !== "indexed" ? (
          <div className="screen-line-bottom px-4 py-4">
            <p className="text-ui text-muted-foreground">
              Nội dung sẽ được gửi tới Azure OpenAI. Chat tạm dừng trong lúc lập chỉ mục. Mức chi phí là ước tính.
            </p>
            <div className="mt-3">
              <Button variant="solid" disabled={busy || estimate == null} onClick={() => estimate != null && void confirm(estimate)}>
                {`Lập chỉ mục ${preview.new_passages} đoạn, ${needsConfirm && estimate != null ? usdLabel(estimate) : preview.estimate_label}`}
              </Button>
            </div>
            {needsConfirm && indexJob?.error ? <p className="mt-3 text-ui">{indexJob.error}</p> : null}
          </div>
        ) : null}
        {running ? (
          <p className="screen-line-bottom px-4 py-3 text-ui" aria-live="polite">
            {progressText(indexJob?.progress)}
          </p>
        ) : null}
        {failed ? (
          <div className="screen-line-bottom px-4 py-4">
            <p className="text-ui">{indexJob?.error || "Lập chỉ mục chưa xong. Chỉ mục cũ vẫn dùng được."}</p>
            <div className="mt-3 flex gap-2">
              <Button variant="solid" disabled={busy || !preview?.can_index} onClick={() => preview && void confirm(preview.estimate_usd)}>
                Thử lại
              </Button>
              <Button
                disabled={busy}
                onClick={() => {
                  if (!record) return;
                  setBusy(true);
                  cancelUpload(record.id)
                    .then(() => getUpload(record.id))
                    .then(setRecord)
                    .catch((err: Error) => setError(err.message))
                    .finally(() => setBusy(false));
                }}
              >
                Hủy
              </Button>
            </div>
          </div>
        ) : null}
        {succeeded && firstDoc ? (
          <div className="screen-line-bottom px-4 py-4">
            <p className="text-ui">Đã lập chỉ mục xong.</p>
            <Link to={`${documentHref(firstDoc.id)}&from=list`} className="mt-2 inline-block text-ui underline">
              Mở văn bản
            </Link>
          </div>
        ) : null}
      </div>
    </div>
  );
}

function progressText(progress: { label?: string; done?: number; total?: number } | null | undefined) {
  if (!progress) return "sao chép";
  if (progress.total) return `${progress.label || "trích xuất"} ${progress.done ?? 0}/${progress.total}`;
  return progress.label || "sao chép";
}

function usdLabel(amount: number) {
  const digits = amount >= 0.01 ? 2 : 4;
  return `khoảng ${amount.toFixed(digits).replace(".", ",")} USD`;
}
