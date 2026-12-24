import type { ConversationSummary } from "../types";

export function groupConversations(items: ConversationSummary[]) {
  const now = new Date();
  const startToday = new Date(now.getFullYear(), now.getMonth(), now.getDate()).getTime();
  const weekAgo = startToday - 6 * 24 * 60 * 60 * 1000;
  const groups = [
    { label: "Hôm nay", items: [] as ConversationSummary[] },
    { label: "7 ngày qua", items: [] as ConversationSummary[] },
    { label: "Trước đó", items: [] as ConversationSummary[] },
  ];
  for (const item of items) {
    const t = Date.parse(item.updated_at);
    if (t >= startToday) groups[0].items.push(item);
    else if (t >= weekAgo) groups[1].items.push(item);
    else groups[2].items.push(item);
  }
  return groups.filter((g) => g.items.length);
}
