export type PendingDelete = { id: string; title: string };

export type DeleteQueue = { pending: PendingDelete | null };

export function emptyDeleteQueue(): DeleteQueue {
  return { pending: null };
}

export function startDelete(queue: DeleteQueue, item: PendingDelete): { queue: DeleteQueue; flushId: string | null } {
  const flushId = queue.pending && queue.pending.id !== item.id ? queue.pending.id : null;
  return { queue: { pending: item }, flushId };
}

export function undoDelete(queue: DeleteQueue): { queue: DeleteQueue; restoreId: string | null } {
  return { queue: emptyDeleteQueue(), restoreId: queue.pending?.id ?? null };
}

export function finishDelete(queue: DeleteQueue, id: string): DeleteQueue {
  if (queue.pending?.id !== id) return queue;
  return emptyDeleteQueue();
}

export function failDelete(queue: DeleteQueue, id: string): DeleteQueue {
  return finishDelete(queue, id);
}
