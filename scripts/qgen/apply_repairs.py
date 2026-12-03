"""Apply student review notes while preserving originals and provenance."""
from __future__ import annotations

import json
import re
from copy import deepcopy
from pathlib import Path

from .anchors import read_jsonl
from .export import read_review

UNQUOTED = {
    "r0098": "TB 184/2022/VHU/TB và TB 11/MYH24/VHU/TB của Trường Đại học Văn Hiến",
    "r0323": "Quy chế đào tạo của Đại học Bách khoa Hà Nội, QĐ 3095/QĐ–ĐHBK-ĐT",
    "r0315": "TB 91/MYH26/VHU/TB và TB 123/MYH23/VHU/TB của Trường Đại học Văn Hiến",
    "r0290": "TB 70/MYH26/VHU/TB và TB 104/2022/VHU/TB của Trường Đại học Văn Hiến",
}

# These changes follow explicit answer corrections, transcribed from the cited passages.
ANSWER_FIXES = {
    "r0229": [("quy định pháp luật; đảm bảo quyền sở hữu của ĐHQGHN; quyền sở hữu của đơn vị thành viên, "
              "trực thuộc; quyền và lợi ích hợp pháp của các bên liên quan")],
    "r0067": [("Tạo điều kiện cho nghiên cứu sinh tham gia các đề tài, dự án nghiên cứu có liên quan đến "
              "hướng nghiên cứu và đề tài luận án, tìm kiếm nguồn kinh phí hỗ trợ nghiên cứu sinh thực hiện đề tài luận án")],
    "r0035": [("ký chứng chỉ Giáo dục quốc phòng và an ninh, cấp lại, cấp bản sao từ sổ gốc, chỉnh sửa, "
              "thu hồi, hủy bỏ chứng chỉ")],
    "r0049": [("thông báo tuyển sinh; tiếp nhận hồ sơ dự tuyển; tổ chức xét tuyển và công nhận trúng tuyển; "
              "tổng kết công tác tuyển sinh; quyết định khen thưởng, kỷ luật; báo cáo kịp thời kết quả công tác "
              "tuyển sinh cho Bộ Giáo dục và Đào tạo")],
    "r0046": ["Nghiên cứu sinh không có tên trong danh sách thẩm định luận án hoặc thẩm định quá trình đào tạo"],
    "r0255": ["điểm đánh giá năng lực, điểm khác do đơn vị quy định"],
}


def repair_question(item_id, question, note):
    if item_id in UNQUOTED:
        return question.rstrip(" ?") + f" ({UNQUOTED[item_id]})?"
    # Quoted text before the instruction is often an example of ambiguity, not a replacement.
    instruction = re.split(r"Sửa(?: câu hỏi)?:", note, maxsplit=1, flags=re.IGNORECASE)[-1]
    instruction = re.split(r"\.\s*(?:Đáp án|Lưu ý)", instruction, maxsplit=1, flags=re.IGNORECASE)[0]
    quotes = re.findall(r'"([^"]+)"', instruction)
    full_questions = [text.strip() for text in quotes if text.strip().endswith("?")]
    if full_questions:
        return full_questions[-1]
    if quotes:
        return question.rstrip(" ?") + " (" + "; ".join(quotes) + ")?"
    # Several notes specify document numbers without quotation marks.
    match = re.search(r"nêu rõ\s+(.+?)\.?$", instruction, flags=re.IGNORECASE)
    if match:
        return question.rstrip(" ?") + f" ({match.group(1).rstrip('.')})?"
    raise ValueError(f"{item_id}: cannot safely interpret student repair: {note}")


def repair_graph(graph, reviews):
    by_id = {str(row["id"]): row for row in reviews}
    if set(by_id) != {row["seed_id"] for row in graph} or len(by_id) != len(reviews):
        raise ValueError("graph review IDs differ")
    result = []
    for item in graph:
        item = deepcopy(item)
        review = by_id[item["seed_id"]]
        label = str(review["student_valid"] or "").strip().casefold()
        if label not in {"đ", "đúng", "s", "sai"}:
            raise ValueError(f"{item['seed_id']}: missing student label")
        draft = item["draft"]
        draft["question_original"] = draft["question"]
        draft["student_fixed"] = label in {"s", "sai"}
        if draft["student_fixed"]:
            note = str(review.get("student_fix") or "").strip()
            if not note:
                raise ValueError(f"{item['seed_id']}: missing correction note")
            draft["question"] = repair_question(item["seed_id"], draft["question"], note)
            draft["student_fix_note"] = note
            if item["seed_id"] in ANSWER_FIXES:
                draft["answers"] = ANSWER_FIXES[item["seed_id"]]
            if item["seed_id"] == "r0106":
                # Explicitly proposed by Codex and approved by the student: both notices
                # mention the old answer, so compare their distinct qualifying conditions.
                draft["question"] = ("Theo TB 98/MYH24/VHU/TB và TB 104/2022/VHU/TB của Trường Đại học "
                                     "Văn Hiến, hình thức thi khác phải phù hợp với yếu tố nào tương ứng?")
                draft["answers"] = ["đề cương chi tiết học phần", "tính chất của học phần"]
                draft["answer_all"] = True
                draft["gold_pids_original"] = list(draft["gold_pids"])
                draft["gold_pids"] = ["98/MYH24/VHU/TB#M2", "104/2022/VHU/TB#M2"]
                draft["fixed_by"] = "codex-đề xuất, học viên duyệt"
                item["seed"]["pids_original"] = list(item["seed"]["pids"])
                item["seed"]["pids"] = list(draft["gold_pids"])
            if item["seed_id"] == "r0238":
                draft["question"] = draft["question"].replace(
                    "Viện phải", "Viện Đào tạo mở và Công nghệ thông tin – Đại học Huế phải")
                draft["fixed_by"] = "codex-đề xuất, học viên duyệt"
            if item["seed_id"] == "r0286":
                draft["question"] = ("Theo QĐ 1528/QĐ-ĐHH của Đại học Huế, khoản 1 Điều 24 quy định hình thức "
                                     "đào tạo nào, và khoản 7 áp dụng quy chế nào để đánh giá, tính điểm học phần?")
                draft["answers"] = ["chính quy", "Quy chế đào tạo đại học theo hệ thống tín chỉ tại Đại học Huế"]
                draft["answer_all"] = True
                draft["fixed_by"] = "codex-đề xuất, học viên duyệt"
        result.append(item)
    return result


def repair_manual(manual, reviews):
    by_id = {str(row["id"]): row for row in reviews}
    if set(by_id) != {row["id"] for row in manual} or len(by_id) != len(reviews):
        raise ValueError("manual review IDs differ")
    result = []
    for row in manual:
        row = deepcopy(row)
        review = by_id[row["id"]]
        label = str(review["student_ok (Đ/S)"] or "").strip().casefold()
        if label not in {"đ", "đúng", "s", "sai"}:
            raise ValueError(f"{row['id']}: missing student label")
        row["question_original"] = row["question"]
        row["student_fixed"] = label in {"s", "sai"}
        row["student_reviewed"] = True
        if row["student_fixed"]:
            row["student_fix_note"] = review["sửa (nếu có)"]
        if row["id"] == "m044":
            row["answers"] = ["tác giả", "Bên môi giới", "ĐHQGHN", "đơn vị chủ trì"]
        elif row["id"] == "m045":
            row["answers"] = ["Tự ý bỏ học hoặc bỏ thi", "cảnh báo kết quả học tập", "kỷ luật lần thứ hai",
                              "học phí", "Thời gian học tập vượt quá giới hạn"]
        result.append(row)
    return result


def main():
    root = Path("data/qgen")
    graph = repair_graph(read_jsonl(root / "final_graph.jsonl"), read_review(root / "review_graph_222.xlsx"))
    manual = repair_manual(read_jsonl(root / "manual_50.jsonl"), read_review(root / "manual_50_review.csv"))
    for name, rows in (("repaired_graph.jsonl", graph), ("repaired_manual.jsonl", manual)):
        (root / name).write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
    print("Bốn câu có ghi chú không có trích dẫn:")
    for row in graph:
        if row["seed_id"] in UNQUOTED:
            print(f"{row['seed_id']}: {row['draft']['question']}")
    print(f"graph={len(graph)}; manual={len(manual)}")


if __name__ == "__main__":
    main()
