import assert from "node:assert/strict";
import { test } from "node:test";
import { initialSchool, saveSchool } from "./school";

function memory() {
  const data = new Map<string, string>();
  return { getItem: (key: string) => data.get(key) ?? null, setItem: (key: string, value: string) => void data.set(key, value) };
}

test("chat mới dùng trường chọn gần nhất", () => {
  const storage = memory();
  assert.equal(initialSchool(storage, null, []), "");
  saveSchool(storage, "a", "Đại học Huế");
  assert.equal(initialSchool(storage, null, []), "Đại học Huế");
});

test("mỗi cuộc trò chuyện giữ trường riêng, kể cả khi đã chọn mọi trường", () => {
  const storage = memory();
  saveSchool(storage, "a", "");
  saveSchool(storage, "b", "Đại học Huế");
  const messages = [{ role: "assistant", school: "Đại học Văn Hiến" }];
  assert.equal(initialSchool(storage, "a", messages), "");
  assert.equal(initialSchool(storage, "b", messages), "Đại học Huế");
});

test("chưa có lựa chọn lưu thì theo câu trả lời gần nhất, chat cũ không có trường thì để trống", () => {
  const storage = memory();
  saveSchool(storage, null, "Đại học Huế");
  assert.equal(initialSchool(storage, "c", [{ role: "user" }, { role: "assistant", school: "Đại học Văn Hiến" }, { role: "user" }]), "Đại học Văn Hiến");
  assert.equal(initialSchool(storage, "d", [{ role: "assistant" }]), "");
});
