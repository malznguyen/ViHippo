import { Link } from "react-router-dom";
import { Composer } from "../components/Composer";
import { formatDate } from "../format";
import { engineNotice, pauseNotice, SAMPLE_QUESTIONS, type School, type StatusPayload } from "../types";

export function EmptyChat({
  status,
  draft,
  setDraft,
  busy,
  onSend,
  autoFocus = true,
  locked = false,
  schools,
  school,
  onSchool,
}: {
  status: StatusPayload | null;
  draft: string;
  setDraft: (value: string) => void;
  busy: boolean;
  onSend: () => void;
  autoFocus?: boolean;
  locked?: boolean;
  schools: School[];
  school: string;
  onSchool: (value: string) => void;
}) {
  const count = status?.document_count ?? "—";
  const until = status ? formatDate(status.reference_date) : "—";
  const notice = engineNotice(status);
  return (
    <div className="flex min-h-0 flex-1 flex-col overflow-y-auto">
      <div className="mx-auto flex w-full max-w-[720px] flex-1 flex-col justify-center px-4 pb-[12vh]">
        <h1 className="text-center text-page font-medium tracking-tight">Hỏi kho văn bản</h1>
        {notice ? <p className="mt-4 text-center text-ui text-muted-foreground">{notice}</p> : null}
        <div className="mt-6">
          {locked ? (
            <p className="mb-3 text-center text-ui text-muted-foreground">
              {pauseNotice(status)}{" "}
              <Link to={status?.job_kind === "delete" ? "/documents" : status?.upload_id ? `/uploads/${status.upload_id}` : "/documents"} className="text-foreground underline">
                Xem tiến độ
              </Link>
            </p>
          ) : null}
          <Composer draft={draft} setDraft={setDraft} busy={busy} onSend={onSend} autoFocus={autoFocus} disabled={locked} schools={schools} school={school} onSchool={onSchool} menuPlacement="bottom" />
        </div>
        <div className="mt-4 flex flex-col">
          {SAMPLE_QUESTIONS.map((q) => (
            <button
              key={q}
              type="button"
              className="rounded-lg px-3 py-2.5 text-left text-ui text-muted-foreground transition-colors duration-150 hover:bg-accent-muted hover:text-foreground"
              onClick={() => setDraft(q)}
            >
              {q}
            </button>
          ))}
        </div>
        <p className="mt-6 text-center text-meta text-muted-foreground">
          {count} văn bản, hiệu lực tính đến {until}
        </p>
      </div>
    </div>
  );
}
