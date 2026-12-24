import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { getConversation, listSchools, sendMessage } from "../api";
import { Composer } from "../components/Composer";
import { initialSchool, saveSchool } from "../lib/school";
import {
  adoptCreatedSession,
  canApplyResult,
  readSession,
  writeSession,
  type SendSession,
} from "../lib/sendState";
import { engineNotice, pauseNotice, STAGE_LABELS, type AssistantMessage, type ChatMessage, type Conversation, type School, type Source, type StatusPayload } from "../types";
import { ChatTurn, ErrorTurn, PendingTurn } from "./ChatTurn";
import { EmptyChat } from "./EmptyChat";

const DRAFT_KEY = "vihippo-draft:";

function isAssistant(msg: ChatMessage): msg is AssistantMessage {
  return msg.role === "assistant";
}

function draftKey(id: string | null) {
  return DRAFT_KEY + (id ?? "new");
}

export function ChatScreen({
  conversationId,
  status,
  currentPid,
  active = true,
  onCreated,
  onOpenCitation,
  onSettled,
}: {
  conversationId: string | null;
  status: StatusPayload | null;
  currentPid?: string | null;
  active?: boolean;
  onCreated: (content: string) => Promise<string>;
  onOpenCitation: (src: Source, button: HTMLButtonElement) => void;
  onSettled?: () => void;
}) {
  const navigate = useNavigate();
  const location = useLocation();
  const [conv, setConv] = useState<Conversation | null>(null);
  const [draft, setDraftState] = useState("");
  const [sessions, setSessions] = useState<Record<string, SendSession>>({});
  const [away, setAway] = useState(false);
  const [schools, setSchools] = useState<School[]>([]);
  const [school, setSchoolState] = useState("");
  const scroller = useRef<HTMLDivElement>(null);
  const questionRefs = useRef<Record<string, HTMLElement | null>>({});
  const pinned = useRef(true);
  const openId = useRef(conversationId);
  const loadGen = useRef(0);
  const sessionsRef = useRef(sessions);
  openId.current = conversationId;
  sessionsRef.current = sessions;

  const session = readSession(sessions, conversationId);
  const setDraft = (value: string) => {
    setDraftState(value);
    localStorage.setItem(draftKey(conversationId), value);
  };
  const setSchool = (value: string) => {
    setSchoolState(value);
    saveSchool(localStorage, conversationId, value);
  };
  const patch = (id: string | null, next: Partial<SendSession>) => {
    setSessions((prev) => writeSession(prev, id, next));
  };

  const load = useCallback(async (id: string | null) => {
    const gen = ++loadGen.current;
    if (!id) {
      setConv(null);
      setSchoolState(initialSchool(localStorage, null, []));
      return;
    }
    const data = await getConversation(id);
    if (gen !== loadGen.current || openId.current !== id) return;
    setConv(data);
    setSchoolState(initialSchool(localStorage, id, data.messages));
  }, []);

  useEffect(() => {
    if (!active) return;
    listSchools().then(setSchools).catch(() => undefined);
  }, [active, status?.document_count]);

  useEffect(() => {
    pinned.current = true;
    setAway(false);
    setDraftState(localStorage.getItem(draftKey(conversationId)) ?? "");
    load(conversationId).catch((err: Error) => {
      if (openId.current === conversationId) patch(conversationId, { error: err.message });
    });
  }, [load, conversationId]);

  const turns = useMemo(() => pairTurns(conv?.messages ?? []), [conv]);

  useEffect(() => {
    const el = scroller.current;
    if (!el) return;
    const onScroll = () => {
      const nextAway = el.scrollHeight - el.scrollTop - el.clientHeight > 80;
      setAway(nextAway);
      if (nextAway) pinned.current = false;
    };
    el.addEventListener("scroll", onScroll);
    return () => el.removeEventListener("scroll", onScroll);
  }, [conversationId]);

  async function submit(text: string, retryMessageId?: string) {
    const content = text.trim();
    const startId = conversationId;
    const current = readSession(sessionsRef.current, startId);
    if (!content || current.busy || status?.engine === "indexing") return;
    const engineCold = Boolean(status && !status.fake && ["cold", "loading", "error"].includes(status.engine));
    patch(startId, {
      busy: true,
      error: null,
      pending: content,
      pendingUserId: retryMessageId ?? null,
      stage: engineCold ? STAGE_LABELS.loading : STAGE_LABELS.retrieving,
      freshId: null,
    });
    pinned.current = true;
    setAway(false);
    if (!retryMessageId) setDraft("");
    let id = startId;
    try {
      if (!id) {
        id = await onCreated(content);
        saveSchool(localStorage, id, school);
        setSessions((prev) => adoptCreatedSession(prev, id as string));
        if (openId.current == null && location.pathname === "/") navigate(`/c/${id}`);
      }
      const sendId = id;
      await sendMessage(
        sendId,
        content,
        {
          onStage: (name) => patch(sendId, { stage: STAGE_LABELS[name] ?? name }),
          onDone: async (message) => {
            const freshId = message && typeof message === "object" && "id" in message ? String((message as { id: string }).id) : null;
            patch(sendId, { pending: null, pendingUserId: null, stage: null, error: null, busy: false, freshId });
            if (canApplyResult(openId.current, sendId)) await load(sendId);
            onSettled?.();
          },
          onError: (message) => {
            patch(sendId, { error: message, stage: null, busy: false });
            if (canApplyResult(openId.current, sendId)) {
              load(sendId)
                .then(() => patch(sendId, { pending: null }))
                .catch(() => undefined);
            }
          },
        },
        undefined,
        retryMessageId,
        school,
      );
    } catch (err) {
      const failId = id;
      patch(failId, { error: err instanceof Error ? err.message : "Không trả lời được lúc này.", busy: false, stage: null });
    } finally {
      patch(id, { busy: false });
    }
  }

  useEffect(() => {
    if (!pinned.current) return;
    const el = scroller.current;
    if (el && (session.pending || session.stage)) el.scrollTop = el.scrollHeight;
  }, [session.pending, session.stage]);

  useEffect(() => {
    if (!session.freshId || !pinned.current) return;
    questionRefs.current[session.freshId]?.scrollIntoView({ block: "start" });
  }, [session.freshId, conv]);

  if (!conversationId) {
    return (
      <EmptyChat
        status={status}
        draft={draft}
        setDraft={setDraft}
        busy={session.busy}
        autoFocus={active}
        onSend={() => submit(draft)}
        locked={status?.engine === "indexing"}
        schools={schools}
        school={school}
        onSchool={setSchool}
      />
    );
  }

  const last = turns[turns.length - 1];
  const lastUnanswered = Boolean(last && !last.answer);
  const pendingShown = Boolean(session.pending && !lastUnanswered);
  const notice = engineNotice(status);

  return (
    <div className="flex min-h-0 flex-1 flex-col">
      <div id="chat-scroll" ref={scroller} className="chat-scroll relative min-h-0 flex-1 overflow-y-auto">
        <div className="mx-auto w-full max-w-[720px] px-4 pt-6">
          {notice ? <p className="mb-6 text-ui text-muted-foreground">{notice}</p> : null}
          {turns.map((turn, index) => {
            const isLast = index === turns.length - 1;
            const waiting = isLast && !turn.answer && session.busy;
            return (
              <div
                key={turn.questionId}
                ref={(el) => {
                  if (turn.answer) questionRefs.current[turn.answer.id] = el;
                }}
              >
                {turn.answer ? (
                  <ChatTurn
                    question={turn.question}
                    answer={turn.answer}
                    standalone={turn.answer.standalone_question}
                    animate={session.freshId === turn.answer.id}
                    currentPid={currentPid}
                    onOpen={onOpenCitation}
                  />
                ) : waiting ? (
                  <PendingTurn question={turn.question} stage={session.stage} />
                ) : (
                  <ErrorTurn
                    question={turn.question}
                    message={isLast ? session.error ?? "Câu hỏi chưa có câu trả lời." : "Câu hỏi chưa có câu trả lời."}
                    onRetry={isLast ? () => submit(turn.question, turn.questionId) : undefined}
                  />
                )}
              </div>
            );
          })}
          {pendingShown && !session.error ? <PendingTurn question={session.pending ?? ""} stage={session.stage} /> : null}
          {session.error && session.pending && pendingShown ? (
            <ErrorTurn question={session.pending} message={session.error} onRetry={() => submit(session.pending ?? "", session.pendingUserId ?? undefined)} />
          ) : null}
        </div>
        {away ? (
          <button
            type="button"
            className="sticky bottom-3 left-1/2 z-[var(--z-header)] -translate-x-1/2 rounded-lg border border-border bg-background px-3 py-1.5 text-ui shadow-lg"
            onClick={() => {
              pinned.current = true;
              setAway(false);
              scroller.current?.scrollTo({ top: scroller.current.scrollHeight });
            }}
          >
            {session.freshId ? "Có câu trả lời mới" : "Xuống cuối"}
          </button>
        ) : null}
      </div>
      <div className="composer-dock relative">
        <div className="pointer-events-none absolute inset-x-0 -top-6 h-6 bg-gradient-to-b from-transparent to-background" />
        <div className="mx-auto w-full max-w-[720px] px-4 pb-3">
          {status?.engine === "indexing" ? <IndexNote status={status} /> : null}
          <Composer
            draft={draft}
            setDraft={setDraft}
            busy={session.busy}
            autoFocus={active}
            disabled={status?.engine === "indexing"}
            schools={schools}
            school={school}
            onSchool={setSchool}
            onSend={() => submit(draft)}
          />
        </div>
      </div>
    </div>
  );
}
function IndexNote({ status }: { status: StatusPayload }) {
  const href = status.job_kind === "delete" ? "/documents" : status.upload_id ? `/uploads/${status.upload_id}` : "/documents";
  return (
    <p className="mb-3 text-ui text-muted-foreground">
      {pauseNotice(status)}{" "}
      <Link to={href} className="text-foreground underline">
        Xem tiến độ
      </Link>
    </p>
  );
}

function pairTurns(messages: ChatMessage[]) {
  const turns: { questionId: string; question: string; answer?: AssistantMessage }[] = [];
  for (const msg of messages) {
    if (msg.role === "user") turns.push({ questionId: msg.id, question: msg.content });
    else if (isAssistant(msg) && turns.length) turns[turns.length - 1].answer = msg;
  }
  return turns;
}
