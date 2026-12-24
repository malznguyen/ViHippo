// Mở Vite trên localhost, rồi dùng playwright-cli run-code --filename=tests/delete.playwright.js.
async page => {
  const base = page.url().split("/").slice(0, 3).join("/");
  const doc = {
    id: "200/QĐ", so: "200/QĐ", source: "upload", trich_yeu: "Sửa đổi quy chế", status: "valid",
    passages: [], relations: [], raw: "Điều 1. Phạm vi",
  };
  const kept = { ...doc, id: "100/QĐ", so: "100/QĐ", source: "corpus", trich_yeu: "Quy chế đào tạo" };
  const source = { doc_id: doc.id, pid: "p1", cited: true, n: 1, citation: "Điều 1", text: "Đoạn đã lưu" };
  const messages = [
    { id: "q", role: "user", content: "Phạm vi?" },
    { id: "a", role: "assistant", content: "Theo Điều 1", sources: [
      { ...source, n: 2, pid: "p2", cited: false, text: "Sai đoạn" }, source,
    ] },
  ];
  const changes = Array.from({ length: 40 }, (_, i) => ({
    pid: String(i), short: kept.trich_yeu, label: `Điều 1, Khoản ${i + 1}`, before: "amended", after: "valid",
  }));
  let running = false;
  let deleted = false;
  const job = { id: "d", kind: "delete", upload_id: "u", progress: { label: "xóa khỏi chỉ mục" } };
  await page.route("**/api/**", async route => {
    const path = route.request().url().split("/api/")[1].split("?")[0];
    const send = (json, status = 200) => route.fulfill({ json, status });
    switch (path) {
      case "status":
        return send({ engine: running ? "indexing" : "ready", fake: true, document_count: deleted ? 1 : 2,
          ...(running && { job_id: job.id, job_kind: job.kind, job_progress: job.progress }) });
      case "conversations": return send([]);
      case "conversations/saved": return send({ id: "saved", messages });
      case "documents": return send(deleted ? [kept] : [doc, kept]);
      case "document": return deleted ? send({ detail: "Không tìm thấy văn bản." }, 404) : send(doc);
      case "documents/delete-preview": return send({ documents: [doc], passages: 40, status_changes: changes });
      case "documents/delete":
        running = true;
        return send({ ...job, status: "running" });
      case "jobs/d": return send({ ...job, status: deleted ? "succeeded" : "running" });
      case "uploads/u":
        return send({ id: "u", status: deleted ? "deleted" : "indexed", original_name: "qc.docx",
          job: { ...job, status: deleted ? "succeeded" : "failed" },
          preview: { documents: [doc], warnings: [], status_changes: [], can_index: true, new_passages: 40 } });
      default: return send({}, 404);
    }
  });
  const check = (ok, message) => { if (!ok) throw new Error(message); };
  const button = name => page.getByRole("button", { name, exact: true });
  const checkUpload = async () => {
    await page.goto(base + "/uploads/u");
    await page.getByText("qc.docx").waitFor();
    check(!await page.getByText(/Thử lại|Đã lập chỉ mục xong|Lập chỉ mục 40/).count(), "Nhầm job xóa với lập chỉ mục");
  };
  await page.setViewportSize({ width: 375, height: 812 });
  await checkUpload();
  await page.goto(base + "/documents");
  const rows = page.locator("#docs-scroll button");
  await rows.first().click();
  const opener = button("Xóa văn bản");
  await opener.click();
  const dialog = page.getByRole("dialog");
  await dialog.getByText(/Điều 1, Khoản 40/).waitFor();
  check(await dialog.evaluate(el => {
    const rect = el.getBoundingClientRect();
    const list = el.querySelector("ul").parentElement;
    return rect.top >= 0 && rect.bottom <= innerHeight && list.scrollHeight > list.clientHeight
      && document.activeElement.textContent === "Giữ lại";
  }), "Hộp tràn màn hình hoặc sai focus");
  for (const key of ["Tab", "Tab", "Shift+Tab", "Shift+Tab"]) {
    await page.keyboard.press(key);
    check(await dialog.evaluate(el => el.contains(document.activeElement)), "Focus ra ngoài hộp");
  }
  await page.keyboard.press("Escape");
  check(await opener.evaluate(el => el === document.activeElement), "Không trả focus");
  await opener.click();
  await dialog.getByRole("button", { name: "Xóa văn bản" }).click();
  const progress = page.getByText("Đang xóa: xóa khỏi chỉ mục");
  await progress.waitFor();
  await page.reload();
  await progress.waitFor();
  await button("Đóng trình xem").click();
  await rows.nth(1).waitFor();
  running = false;
  deleted = true;
  await page.getByText("Đã xóa văn bản", { exact: true }).waitFor({ timeout: 5000 });
  await rows.nth(1).waitFor({ state: "detached" });
  await rows.getByText(kept.trich_yeu).waitFor();
  check(!await page.getByRole("group", { name: "Lọc nguồn" }).count(), "Vẫn còn bộ lọc tải lên");
  await checkUpload();
  await page.goto(base + "/c/saved");
  await page.locator("button[title*='Điều 1']").click();
  await page.getByText(source.text).waitFor();
  await page.reload();
  await page.getByText("Văn bản này đã bị xóa khỏi kho.").waitFor();
  await page.getByText(source.text).waitFor();
}
