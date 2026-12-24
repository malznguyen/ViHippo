export type EngineState = "missing" | "cold" | "loading" | "ready" | "indexing" | "error" | "mismatch";

export type StatusPayload = {
  engine: EngineState;
  engine_detail?: string | null;
  reference_date: string;
  document_count: number;
  fake: boolean;
  upload_id?: string | null;
  job_id?: string | null;
  job_kind?: "index" | "delete" | null;
  job_progress?: { stage: string; label: string; done: number; total: number } | null;
};

export function pauseNotice(status: StatusPayload | null): string {
  if (status?.job_kind === "delete") return "Đang xóa văn bản. Chat tạm dừng cho đến khi xong.";
  return "Đang lập chỉ mục. Chat tạm dừng cho đến khi xong.";
}

export function engineNotice(status: StatusPayload | null): string | null {
  if (!status || status.fake) return null;
  if (status.engine === "missing") {
    return "Chưa có chỉ mục cho app. Chạy python -m vihippo.chat.bootstrap rồi khởi động lại. Thư viện văn bản và lịch sử vẫn dùng được.";
  }
  if (status.engine === "error") {
    const detail = status.engine_detail?.trim();
    return detail && detail !== "Không nạp được chỉ mục. Hãy thử lại."
      ? `Không nạp được chỉ mục. Hãy thử lại. ${detail}`
      : "Không nạp được chỉ mục. Hãy thử lại.";
  }
  if (status.engine === "mismatch") {
    return "Chỉ mục không khớp cấu hình. Hãy kiểm tra file .env.";
  }
  return null;
}

export type ConversationSummary = {
  id: string;
  title: string;
  created_at: string;
  updated_at: string;
};

export type School = { name: string; count: number };

export type Source = {
  n: number;
  cited: boolean;
  pid: string;
  doc_id: string;
  citation: string;
  locator?: string;
  doc_title?: string;
  unit?: string | null;
  text: string;
  status: string;
  status_note: string;
  superseded_by: string | null;
};

export type UserMessage = {
  id: string;
  role: "user";
  content: string;
  created_at: string;
};

export type AssistantMessage = {
  id: string;
  role: "assistant";
  content: string;
  refused: boolean;
  explanation: string;
  standalone_question: string | null;
  sources: Source[];
  time_scope: { kind: string; as_of: string | null };
  school?: string | null;
  created_at: string;
};

export type ChatMessage = UserMessage | AssistantMessage;

export type Conversation = ConversationSummary & {
  messages: ChatMessage[];
};

export type DocumentSummary = {
  id: string;
  so: string | null;
  short: string;
  trich_yeu: string;
  ngay_ban_hanh: string | null;
  status: string;
  source: "corpus" | "upload";
  school: string;
};

export type PassageInfo = {
  pid: string;
  label: string;
  citation: string;
  dieu: number | null;
  khoan: number | null;
  unit: string;
  text: string;
  dieu_title: string | null;
  char_start: number;
  char_end: number;
  status: string;
  status_note: string;
  superseded_by: string | null;
};

export type RelationInfo = {
  kind: string;
  label: string;
  direction: "in" | "out";
  doc_id: string;
  pid: string | null;
  short: string;
  external: boolean;
  evidence: string;
};

export type DocumentDetail = DocumentSummary & {
  unit?: string | null;
  loai: string;
  hieu_luc: string | null;
  het_hieu_luc: string | null;
  status_note: string;
  kem_theo: string | null;
  raw: string;
  passages: PassageInfo[];
  relations: RelationInfo[];
  reference_date: string;
};

export const STATUS_LABELS: Record<string, string> = {
  valid: "Còn hiệu lực",
  amended: "Đã sửa đổi",
  repealed: "Đã bị bãi bỏ hoặc thay thế",
  doc_expired: "Văn bản hết hiệu lực",
  expired: "Văn bản hết hiệu lực",
  not_yet: "Chưa có hiệu lực",
};

export const STAGE_LABELS: Record<string, string> = {
  loading: "Đang nạp chỉ mục, lần đầu có thể mất vài phút",
  rewriting: "Đang viết lại câu hỏi",
  retrieving: "Đang tìm trong văn bản",
  answering: "Đang soạn câu trả lời",
};

export type UploadPassage = {
  pid: string;
  label: string;
  text: string;
  status: string;
};

export type UploadDocument = {
  id: string;
  school?: string;
  loai: string;
  so: string | null;
  short: string;
  trich_yeu: string;
  ngay_ban_hanh: string | null;
  hieu_luc: string | null;
  status: string;
  passages: UploadPassage[];
};

export type UploadPreview = {
  documents: UploadDocument[];
  relations: { kind: string; src_doc: string; dst_doc: string; evidence: string }[];
  warnings: string[];
  status_changes: { pid: string; doc_id: string; label: string; before: string; after: string; note: string }[];
  new_passages: number;
  estimate_usd: number;
  estimate_label: string;
  can_index: boolean;
  refusal: { code: string; message: string; next: string } | null;
  duplicate: { doc_id: string; short: string; so: string | null } | null;
  generation?: string | null;
};

export type UploadJob = {
  id: string;
  upload_id: string;
  status: string;
  progress: { stage: string; label: string; done: number; total: number } | null;
  error: string | null;
  revised_usd: number | null;
  approved_usd: number | null;
  generation?: string | null;
  kind?: "index" | "delete";
};

export type DeletePreview = {
  upload_id: string;
  documents: { id: string; so: string | null; short: string; trich_yeu: string }[];
  passages: number;
  status_changes: { pid: string; doc_id: string; label: string; before: string; after: string; note: string; short?: string }[];
};

export type UploadRecord = {
  id: string;
  original_name: string;
  status: string;
  created_at: string;
  preview: UploadPreview | null;
  job: UploadJob | null;
};

export const SAMPLE_QUESTIONS = [
  "Ký hiệu của phôi cao đẳng là gì (tại Đại học Huế)?",
  "Văn bản nào bị thay thế bởi Quyết định 3828/QĐ-ĐHQGHN?",
  "Quyết định 1089/QĐ-ĐHH của Đại học Huế có hiệu lực từ thời điểm nào?",
];
