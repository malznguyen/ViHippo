import assert from "node:assert/strict";
import test from "node:test";
import { adoptCreatedSession, canApplyResult, emptySession, readSession, writeSession } from "./sendState.ts";

test("trạng thái gửi gắn với id hội thoại", () => {
  let sessions = writeSession({}, "a", { pending: "câu A", busy: true });
  sessions = writeSession(sessions, "b", { pending: "câu B", busy: true });
  assert.equal(readSession(sessions, "a").pending, "câu A");
  assert.equal(readSession(sessions, "b").pending, "câu B");
  assert.equal(readSession(sessions, "c").pending, null);
});

test("kết quả về muộn không áp vào hội thoại đang mở", () => {
  assert.equal(canApplyResult("b", "a"), false);
  assert.equal(canApplyResult("a", "a"), true);
  assert.equal(canApplyResult(null, "a"), false);
});

test("tạo hội thoại mới chuyển phiên từ trang trống", () => {
  const sessions = adoptCreatedSession(writeSession({}, null, { pending: "câu đầu", busy: true }), "id-1");
  assert.equal(readSession(sessions, "id-1").pending, "câu đầu");
  assert.equal(readSession(sessions, null).pending, emptySession().pending);
});
