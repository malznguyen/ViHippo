import assert from "node:assert/strict";
import test from "node:test";
import { reconstruct, splitRaw, stripSpace } from "./document.ts";

const SAMPLE = [
  "ĐẠI HỌC HUẾ",
  "Số: 1504/QĐ-ĐHH",
  "",
  "Điều 1. Phạm vi",
  "1. Quy định này áp dụng.",
  "a) Điểm thứ nhất.",
  "- Gạch đầu dòng.",
  "",
].join("\n");

test("splitRaw giữ nguyên offset và nội dung", () => {
  const lines = splitRaw(SAMPLE);
  assert.equal(reconstruct(lines), SAMPLE);
  assert.equal(stripSpace(reconstruct(lines)), stripSpace(SAMPLE));
  for (const line of lines) {
    assert.equal(SAMPLE.slice(line.start, line.end), line.text);
  }
});

test("phân loại dòng không đổi chữ", () => {
  const kinds = splitRaw(SAMPLE).map((line) => line.kind);
  assert.ok(kinds.includes("header"));
  assert.ok(kinds.includes("dieu"));
  assert.ok(kinds.includes("khoan"));
  assert.ok(kinds.includes("bullet"));
});
