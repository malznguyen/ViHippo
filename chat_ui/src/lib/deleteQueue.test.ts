import assert from "node:assert/strict";
import test from "node:test";
import { emptyDeleteQueue, failDelete, finishDelete, startDelete, undoDelete } from "./deleteQueue.ts";

test("xóa hội thoại thứ hai thì hội thoại trước bị xóa thật", () => {
  const first = startDelete(emptyDeleteQueue(), { id: "b", title: "B" });
  assert.equal(first.flushId, null);
  const second = startDelete(first.queue, { id: "c", title: "C" });
  assert.equal(second.flushId, "b");
  assert.equal(second.queue.pending?.id, "c");
});

test("hoàn tác chỉ khôi phục hội thoại đang chờ", () => {
  const started = startDelete(emptyDeleteQueue(), { id: "c", title: "C" });
  const undone = undoDelete(started.queue);
  assert.equal(undone.restoreId, "c");
  assert.equal(undone.queue.pending, null);
});

test("xóa lỗi thì bỏ trạng thái chờ của đúng id", () => {
  const started = startDelete(emptyDeleteQueue(), { id: "c", title: "C" });
  assert.equal(failDelete(started.queue, "c").pending, null);
  assert.equal(finishDelete(started.queue, "other").pending?.id, "c");
});
