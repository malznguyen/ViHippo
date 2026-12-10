# Nhiệm vụ cho Codex: bước hỏi đáp (sinh câu trả lời có trích dẫn) và các độ đo EM, F1, độ trung thực, từ chối đúng

Đọc `vihippo/eval/runner.py`, `vihippo/eval/metrics.py`, `vihippo/prompts_vi.py` (QA_SYSTEM, format_qa_user),
`vihippo/engine.py` (answer), `docs/so-lieu/SO_LIEU.md`. Mỗi phần một commit, test offline + `ruff check .` sạch.
KHÔNG sửa parser (đóng băng từ `40a01ae`), không lập chỉ mục lại.

## Phạm vi theo đề cương
- Độ đo câu trả lời: **EM, F1, độ trung thực, tỷ lệ từ chối đúng**; thêm thời gian phản hồi.
- Ablation chỉ ở khâu truy xuất → bước hỏi đáp chỉ chạy cho **7 phương pháp**: bm25, dense, hybrid, hybrid+validity,
  hipporag1, hipporag2, vihippo. Bốn biến thể ablation và vihippo-nofuse chỉ chạy truy xuất.
- Cùng một LLM (`gpt-5.6-luna`), cùng prompt, cùng top-5 đoạn (`content`) cho mọi phương pháp. Ghi trung thực tên deployment.

## 1. Sinh câu trả lời
- `vihippo/eval/qa.py`: với mỗi (phương pháp, câu hỏi): lấy top-5 pid từ kết quả truy xuất đã lưu (`ranks.jsonl`, không
  truy xuất lại), dựng prompt từ `content` của 5 đoạn (đánh số [1]–[5] kèm trích dẫn văn bản/điều/khoản), yêu cầu LLM trả
  **JSON**: `answer` (ngắn, ưu tiên trích đúng cụm từ trong đoạn), `citations` (chỉ số đoạn), `refused` (true nếu các đoạn
  không đủ căn cứ), `explanation` (≤ 2 câu). Prompt tiếng Việt, chế độ nghiêm (chỉ dựa vào đoạn được cung cấp, nêu rõ nếu
  khoản đã bị sửa đổi/hết hiệu lực theo trích dẫn). Lưu `qa.jsonl`. Cache sqlite theo prompt.
- Câu hỏi có `as_of`/historical: KHÔNG đưa nhãn as_of vào prompt (hệ thống phải tự hiểu từ câu hỏi).

## 2. Độ đo
- **EM / F1** (dùng `metrics.py` có sẵn, chuẩn hoá NFC, chữ thường, bỏ dấu câu, "03"="3"): lấy max theo các đáp án thay thế.
  `answer_all: true`: EM = 1 nếu mọi thành phần xuất hiện trong câu trả lời; F1 = tỉ lệ thành phần xuất hiện.
  `computed: true` (vd m038): EM/F1 so với đáp án chuẩn như thường. Câu unanswerable không tính EM/F1.
- **Tỷ lệ từ chối đúng**: trên câu unanswerable, tỉ lệ `refused=true`. Báo thêm **tỷ lệ từ chối sai** trên câu có đáp án.
- **Độ trung thực** (faithfulness): LLM kiểm tra (prompt KHÁC prompt trả lời; không thấy đáp án chuẩn) nhận câu hỏi, câu trả
  lời và CHỈ các đoạn được trích dẫn → JSON `supported` ∈ {full, partial, none}, `reason`. Điểm: full=1, partial=0,5, none=0;
  câu trả lời từ chối không tính. Báo trung bình.
- **Độ chính xác trích dẫn** (phụ): tỉ lệ citations nằm trong gold_pids.
- **Thời gian**: tách độ trễ truy xuất (đã có elapsed_ms) và độ trễ sinh câu trả lời; báo trung vị và p90.

## 3. Runner
- `python -m vihippo.eval.qa --run outputs/runs/<run> --methods ... --split dev|test --yes`: đọc ranks.jsonl của run,
  trước khi gọi LLM in số lượt gọi + ước token, hỏi xác nhận.
- Ghi `qa_summary.json` / `qa_summary.md`: bảng EM, F1, trung thực, từ chối đúng, từ chối sai, trích dẫn đúng, độ trễ theo
  phương pháp; tách nhóm graph/manual và theo qtype.
- Test offline với LLM giả (JSON hợp lệ, JSON hỏng, từ chối, answer_all, computed).

## 4. Chạy
- Chạy trên **dev** trước (khi đã có `data/viadmin_mhqa.jsonl` và run truy xuất dev) để kiểm tra prompt; báo 5 ví dụ mỗi loại
  lỗi. Chỉ chỉnh prompt trên dev. Chốt prompt (ghi hash vào meta) rồi mới chạy **test**.
- Cập nhật `docs/so-lieu/SO_LIEU.md` mục 3.4.2 và 3.4.3 sau mỗi lượt (số + file + commit).

Không có UI trong nhiệm vụ này; nếu sau này có UI thì không dùng emoji, chỉ dùng icon (Lucide React).
