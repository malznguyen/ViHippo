export type SendSession = {
  pending: string | null;
  pendingUserId: string | null;
  stage: string | null;
  error: string | null;
  busy: boolean;
  freshId: string | null;
};

export function emptySession(): SendSession {
  return { pending: null, pendingUserId: null, stage: null, error: null, busy: false, freshId: null };
}

export function sessionKey(conversationId: string | null): string {
  return conversationId ?? "new";
}

export function readSession(sessions: Record<string, SendSession>, conversationId: string | null): SendSession {
  return sessions[sessionKey(conversationId)] ?? emptySession();
}

export function writeSession(
  sessions: Record<string, SendSession>,
  conversationId: string | null,
  patch: Partial<SendSession>,
): Record<string, SendSession> {
  const key = sessionKey(conversationId);
  return { ...sessions, [key]: { ...readSession(sessions, conversationId), ...patch } };
}

export function canApplyResult(openId: string | null, resultId: string): boolean {
  return openId === resultId;
}

export function adoptCreatedSession(
  sessions: Record<string, SendSession>,
  createdId: string,
): Record<string, SendSession> {
  const launch = readSession(sessions, null);
  const next = { ...sessions, [createdId]: launch };
  delete next.new;
  return next;
}
