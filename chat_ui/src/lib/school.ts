type Turn = { role: string; school?: string | null };

const PREFIX = "vihippo-school:";
const LAST = `${PREFIX}last`;

/** Trường của cuộc trò chuyện: lựa chọn đã lưu, rồi câu trả lời gần nhất. Chat mới theo lựa chọn gần nhất. */
export function initialSchool(storage: Pick<Storage, "getItem">, conversationId: string | null, messages: Turn[]): string {
  if (!conversationId) return storage.getItem(LAST) ?? "";
  const saved = storage.getItem(PREFIX + conversationId);
  if (saved !== null) return saved;
  const answers = messages.filter((message) => message.role === "assistant");
  return answers[answers.length - 1]?.school ?? "";
}

export function saveSchool(storage: Pick<Storage, "setItem">, conversationId: string | null, school: string): void {
  storage.setItem(LAST, school);
  if (conversationId) storage.setItem(PREFIX + conversationId, school);
}
