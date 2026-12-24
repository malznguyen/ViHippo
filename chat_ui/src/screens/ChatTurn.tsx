import { Check, CircleAlert, Copy } from "lucide-react";
import { useState } from "react";
import { Button } from "../components/Button";
import { IconButton } from "../components/IconButton";
import { SourceChip, SourceRow } from "../components/SourceRow";
import type { AssistantMessage, Source } from "../types";

function QuestionBubble({ question }: { question: string }) {
  return (
    <div className="flex justify-end">
      <p className="sr-only">Bạn hỏi</p>
      <p className="max-w-[80%] rounded-[var(--radius-bubble)] bg-muted px-4 py-2.5 text-answer font-normal whitespace-pre-wrap break-words">
        {question}
      </p>
    </div>
  );
}

export function ChatTurn({
  question,
  answer,
  standalone,
  animate,
  currentPid,
  onOpen,
}: {
  question: string;
  answer?: AssistantMessage;
  standalone?: string | null;
  animate?: boolean;
  currentPid?: string | null;
  onOpen: (src: Source, button: HTMLButtonElement) => void;
}) {
  const [openList, setOpenList] = useState(false);
  const [copied, setCopied] = useState(false);
  const cited = answer?.sources.filter((s) => s.cited) ?? [];
  const others = answer?.sources.filter((s) => !s.cited) ?? [];
  const showStandalone = Boolean(standalone) && standalone !== question;
  const sourceCount = answer?.sources.length ?? 0;
  const listLabel = answer?.refused ? `${sourceCount} đoạn gần nhất` : `${sourceCount} nguồn`;

  async function copyAnswer() {
    if (!answer) return;
    await navigator.clipboard.writeText(answer.content);
    setCopied(true);
    window.setTimeout(() => setCopied(false), 1500);
  }

  return (
    <article className="pb-10">
      <QuestionBubble question={question} />
      {answer ? (
        <div className={`mt-6 ${animate ? "answer-in" : ""}`}>
          <p className="sr-only">Trả lời</p>
          {answer.refused ? (
            <>
              <p className="text-answer text-pretty">Không đủ căn cứ trong kho văn bản.</p>
              {answer.explanation ? <p className="mt-2 text-ui text-muted-foreground text-pretty">{answer.explanation}</p> : null}
            </>
          ) : (
            <>
              <p className="text-answer text-pretty whitespace-pre-wrap">{answer.content}</p>
              {answer.explanation ? <p className="mt-2 text-ui text-muted-foreground text-pretty">{answer.explanation}</p> : null}
            </>
          )}
          {!answer.refused && cited.length ? (
            <div className="mt-3 flex flex-wrap gap-2">
              {cited.map((src) => (
                <SourceChip key={`${answer.id}-${src.n}`} src={src} current={currentPid === src.pid} onOpen={onOpen} />
              ))}
            </div>
          ) : null}
          <div className="mt-2 flex items-center gap-1">
            {!answer.refused ? (
              <IconButton label={copied ? "Đã sao chép" : "Sao chép câu trả lời"} onClick={() => void copyAnswer()}>
                {copied ? <Check className="size-4" strokeWidth={2} /> : <Copy className="size-4" strokeWidth={2} />}
              </IconButton>
            ) : null}
            {sourceCount ? (
              <button
                type="button"
                className="rounded-lg px-2 py-1.5 text-ui text-muted-foreground hover:bg-accent-muted hover:text-foreground"
                aria-expanded={openList}
                onClick={() => setOpenList((v) => !v)}
              >
                {listLabel}
              </button>
            ) : null}
            {answer.school ? <span className="px-2 text-ui text-muted-foreground">{answer.school}</span> : null}
            <span className="sr-only" aria-live="polite">
              {copied ? "Đã sao chép câu trả lời" : ""}
            </span>
          </div>
          {openList ? (
            <div className="mt-2">
              {showStandalone ? <p className="px-3 py-2 text-meta text-muted-foreground">Đã hiểu là: {standalone}</p> : null}
              {(answer.refused ? answer.sources : cited).map((src) => (
                <SourceRow key={`${answer.id}-c-${src.n}`} src={src} current={currentPid === src.pid} onOpen={onOpen} />
              ))}
              {!answer.refused && others.length ? (
                <>
                  <p className="px-3 pt-3 pb-1 text-meta text-muted-foreground">Đã truy xuất, không trích dẫn</p>
                  {others.map((src) => (
                    <SourceRow key={`${answer.id}-o-${src.n}`} src={src} current={currentPid === src.pid} onOpen={onOpen} />
                  ))}
                </>
              ) : null}
            </div>
          ) : null}
        </div>
      ) : null}
    </article>
  );
}

export function PendingTurn({ question, stage }: { question: string; stage: string | null }) {
  return (
    <article className="pb-10">
      <QuestionBubble question={question} />
      <p className="mt-6 text-ui" aria-live="polite">
        <span className="shimmer-text">{stage ?? "Đang tìm trong văn bản"}</span>
      </p>
    </article>
  );
}

export function ErrorTurn({
  question,
  message,
  onRetry,
}: {
  question: string;
  message: string;
  onRetry?: () => void;
}) {
  return (
    <article className="pb-10">
      <QuestionBubble question={question} />
      <div className="mt-6" role="alert">
        <p className="flex items-center gap-2 text-answer">
          <CircleAlert className="size-4 text-destructive" strokeWidth={2} />
          {message}
        </p>
        {onRetry ? (
          <Button variant="outline" className="mt-3" onClick={onRetry}>
            Thử lại
          </Button>
        ) : null}
      </div>
    </article>
  );
}
