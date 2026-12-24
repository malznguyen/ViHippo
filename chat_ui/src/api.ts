import type {
  Conversation,
  ConversationSummary,
  DeletePreview,
  DocumentDetail,
  DocumentSummary,
  School,
  StatusPayload,
  UploadJob,
  UploadRecord,
} from "./types";

async function parseError(res: Response): Promise<string> {
  try {
    const data = await res.json();
    if (typeof data?.detail === "string") return data.detail;
    if (typeof data?.detail?.message === "string") return data.detail.message;
    if (typeof data?.message === "string") return data.message;
  } catch {
    /* ignore */
  }
  return "Không thực hiện được yêu cầu.";
}

export async function uploadFile(file: File): Promise<UploadRecord> {
  const body = new FormData();
  body.append("file", file);
  const res = await fetch("/api/uploads", { method: "POST", body });
  if (!res.ok) throw new Error(await parseError(res));
  return res.json();
}

export async function getUpload(id: string): Promise<UploadRecord> {
  const res = await fetch(`/api/uploads/${id}`);
  if (!res.ok) throw new Error(await parseError(res));
  return res.json();
}

export async function startIndex(id: string, estimateUsd: number): Promise<UploadJob> {
  const res = await fetch(`/api/uploads/${id}/index`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ estimate_usd: estimateUsd }),
  });
  if (!res.ok) throw new Error(await parseError(res));
  return res.json();
}

export async function cancelUpload(id: string): Promise<UploadJob> {
  const res = await fetch(`/api/uploads/${id}/cancel`, { method: "POST" });
  if (!res.ok) throw new Error(await parseError(res));
  return res.json();
}

export async function getStatus(): Promise<StatusPayload> {
  const res = await fetch("/api/status");
  if (!res.ok) throw new Error(await parseError(res));
  return res.json();
}

export async function listConversations(): Promise<ConversationSummary[]> {
  const res = await fetch("/api/conversations");
  if (!res.ok) throw new Error(await parseError(res));
  return res.json();
}

export async function createConversation(): Promise<ConversationSummary> {
  const res = await fetch("/api/conversations", { method: "POST" });
  if (!res.ok) throw new Error(await parseError(res));
  return res.json();
}

export async function getConversation(id: string): Promise<Conversation> {
  const res = await fetch(`/api/conversations/${id}`);
  if (!res.ok) throw new Error(await parseError(res));
  return res.json();
}

export async function renameConversation(id: string, title: string): Promise<Conversation> {
  const res = await fetch(`/api/conversations/${id}`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ title }),
  });
  if (!res.ok) throw new Error(await parseError(res));
  return res.json();
}

export async function deleteConversation(id: string): Promise<void> {
  const res = await fetch(`/api/conversations/${id}`, { method: "DELETE" });
  if (!res.ok) throw new Error(await parseError(res));
}

export async function listDocuments(params: { q?: string; status?: string; source?: string; school?: string }): Promise<DocumentSummary[]> {
  const search = new URLSearchParams();
  if (params.q) search.set("q", params.q);
  if (params.status) search.set("status", params.status);
  if (params.source) search.set("source", params.source);
  if (params.school) search.set("school", params.school);
  const res = await fetch(`/api/documents?${search.toString()}`);
  if (!res.ok) throw new Error(await parseError(res));
  return res.json();
}

export async function listSchools(): Promise<School[]> {
  const res = await fetch("/api/schools");
  if (!res.ok) throw new Error(await parseError(res));
  return res.json();
}

export async function getDocument(id: string): Promise<DocumentDetail | null> {
  const search = new URLSearchParams({ id });
  const res = await fetch(`/api/document?${search.toString()}`);
  if (res.status === 404) return null;
  if (!res.ok) throw new Error(await parseError(res));
  return res.json();
}

export async function getDeletePreview(id: string): Promise<DeletePreview> {
  const search = new URLSearchParams({ id });
  const res = await fetch(`/api/documents/delete-preview?${search.toString()}`);
  if (!res.ok) throw new Error(await parseError(res));
  return res.json();
}

export async function startDelete(id: string): Promise<UploadJob> {
  const search = new URLSearchParams({ id });
  const res = await fetch(`/api/documents/delete?${search.toString()}`, { method: "POST" });
  if (!res.ok) throw new Error(await parseError(res));
  return res.json();
}

export async function getJob(id: string): Promise<UploadJob> {
  const res = await fetch(`/api/jobs/${id}`);
  if (!res.ok) throw new Error(await parseError(res));
  return res.json();
}

export type StreamHandlers = {
  onStage: (stage: string) => void;
  onDone: (message: unknown) => void;
  onError: (message: string) => void;
};

export async function sendMessage(
  conversationId: string,
  content: string,
  handlers: StreamHandlers,
  signal?: AbortSignal,
  retryMessageId?: string,
  school?: string,
) {
  const res = await fetch(`/api/conversations/${conversationId}/messages`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      content,
      ...(retryMessageId ? { retry_message_id: retryMessageId } : {}),
      ...(school ? { school } : {}),
    }),
    signal,
  });
  if (!res.ok) {
    handlers.onError(await parseError(res));
    return;
  }
  if (!res.body) {
    handlers.onError("Máy chủ không trả luồng sự kiện.");
    return;
  }
  const reader = res.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";
  while (true) {
    const { value, done } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });
    const parts = buffer.split("\n\n");
    buffer = parts.pop() ?? "";
    for (const block of parts) {
      let event = "message";
      const dataLines: string[] = [];
      for (const line of block.split("\n")) {
        if (line.startsWith("event:")) event = line.slice(6).trim();
        else if (line.startsWith("data:")) dataLines.push(line.slice(5).trim());
      }
      if (!dataLines.length) continue;
      const raw = dataLines.join("\n");
      let data: unknown = raw;
      try {
        data = JSON.parse(raw);
      } catch {
        /* keep string */
      }
      if (event === "stage" && data && typeof data === "object" && "stage" in data) {
        handlers.onStage(String((data as { stage: string }).stage));
      } else if (event === "done") {
        handlers.onDone(data);
      } else if (event === "error") {
        const message =
          data && typeof data === "object" && "message" in data
            ? String((data as { message: string }).message)
            : "Không trả lời được lúc này.";
        handlers.onError(message);
      }
    }
  }
}
