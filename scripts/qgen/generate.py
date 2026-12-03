"""Generate question drafts from sampled graph paths with a prompt-keyed cache."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sqlite3
import threading
import unicodedata
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

from openai import AzureOpenAI

from vihippo import config
from vihippo.corpus import load_corpus

from .anchors import read_jsonl

SYSTEM = """Bạn soạn câu hỏi cho người hỏi phòng đào tạo, chỉ dùng văn bản và quan hệ được cung cấp.
Mỗi câu hỏi ĐÚNG MỘT thông tin: một con số, thời hạn, mức, tên văn bản, đơn vị hoặc danh sách ngắn.
Không hỏi nhiều ý, không dùng 'và ... ra sao', không hỏi chung 'quy định như thế nào'.
Trả JSON gồm question, answer_span, answer_pid, answers, gold_pids, reasoning, qtype, hops, as_of nếu có.
answer_span PHẢI chép nguyên văn một cụm từ tối đa 15 từ từ content của answer_pid; answer_pid phải
thuộc gold_pids được cung cấp. answers gồm answer_span đầu tiên và tối đa hai biến thể ngắn tương đương
(ví dụ '03 năm' và '3 năm'), không phải nhiều ý khác nhau hay câu văn hoàn chỉnh.
Riêng aggregate, answers gồm tối đa 4 thành phần cần liệt kê, mỗi thành phần chép nguyên văn từ gold;
đặt answer_all=true; answer_span là thành phần đầu và answer_pid là pid chứa thành phần đó.
Với comparison chỉ hỏi một khác biệt cụ thể, trả một span hoặc answer_all=true với đúng 2 span.
Với historical/as_of hỏi một giá trị CŨ tại mốc trước sửa; span lấy từ khoản cũ. Với amended hỏi
một giá trị HIỆN HÀNH, span lấy từ khoản mới. Tất cả gold pid phải cần thiết cho câu đa bước.
Câu tự nhiên, không chứa đáp án; chỉ nêu số ký hiệu khi cho phép. Nếu không thể tạo câu đúng, trả
{\"reject\":true,\"reason\":\"lý do\"}; không bịa. Riêng unanswerable: gold_pids=[], answer_span=null,
answer_pid=null, answers=[một đáp án dự kiến ngắn để dò trong kho]; câu phải không được đoạn trả lời.

Ba ví dụ từ kho demo hư cấu (không phải dữ liệu thật):
1. Đoạn 'Thời gian đào tạo chuẩn của chương trình thạc sĩ là 2 năm học.'
pid Quy chế|Đào tạo trình độ thạc sĩ#Đ2.K1. Câu: 'Thời gian đào tạo chuẩn của chương trình thạc sĩ là bao lâu?'
answer_span='2 năm học', answer_pid='Quy chế|Đào tạo trình độ thạc sĩ#Đ2.K1', answers=['2 năm học'].
2. Đoạn 'Phòng Đào tạo tiếp nhận hồ sơ đề nghị đánh giá đề án không muộn hơn 15 ngày làm việc tính đến ngày họp hội đồng.'
pid 245/QĐ-ĐHABC#Đ1.K1. Câu: 'Hồ sơ đánh giá đề án phải được tiếp nhận trước cuộc họp hội đồng bao lâu?'
answer_span='15 ngày làm việc', answer_pid='245/QĐ-ĐHABC#Đ1.K1', answers=['15 ngày làm việc'].
3. Đoạn 'Hội đồng đánh giá đề án tốt nghiệp gồm 05 thành viên: chủ tịch, thư ký, 02 ủy viên phản biện và 01 ủy viên.'
pid Quy chế|Đào tạo trình độ thạc sĩ#Đ7.K1. Câu: 'Hội đồng đánh giá đề án tốt nghiệp gồm bao nhiêu thành viên?'
answer_span='05 thành viên', answer_pid='Quy chế|Đào tạo trình độ thạc sĩ#Đ7.K1', answers=['05 thành viên','5 thành viên']."""

UNANSWERABLE_SYSTEM = """Dựa trên đoạn có thật và thông tin văn bản, đặt một câu hỏi rõ trường, bối cảnh và một thuộc tính CỤ THỂ mà đoạn gợi ra nhưng không nêu: con số, mức tiền, ngày hoặc đơn vị phụ trách. Không hỏi thông tin đã có trong đoạn. Không giả định thông tin ngoài đoạn là có thật. Trả JSON question, qtype='unanswerable', hops=1, gold_pids=[], answer_span=null, answer_pid=null, answers=['KHÔNG CÓ THÔNG TIN'], search_terms: danh sách 2 đến 4 cụm từ khóa tiếng Việt riêng biệt, quan trọng để dò thuộc tính trên toàn kho. Nếu không đặt được câu rõ ràng thì trả reject=true và reason."""


def normalized(value):
    return " ".join(unicodedata.normalize("NFC", value).casefold().split())


def validate_span(draft, item, corpus):
    if draft.get("reject") is True:
        return "model_rejected"
    if item["qtype"] == "unanswerable":
        return "" if draft.get("gold_pids") == [] and draft.get("answer_span") is None and \
            draft.get("answer_pid") is None else "unanswerable requires empty gold and null span/pid"
    span, pid, gold = draft.get("answer_span"), draft.get("answer_pid"), draft.get("gold_pids")
    if not isinstance(span, str) or not span.strip() or len(span.split()) > 15:
        return "answer_span must be nonempty and at most 15 words"
    if (not isinstance(pid, str) or not isinstance(gold, list) or pid not in gold
            or pid not in item["pids"] or pid not in corpus.passages):
        return "answer_pid must be one of gold_pids and supplied passages"
    relation = item.get("relation") or {}
    if item["qtype"] in {"historical", "as_of"} and relation.get("dst_pids") and pid not in relation["dst_pids"]:
        return "historical answer_pid must identify the old provision"
    if item["qtype"] == "amended" and relation.get("src_pids") and pid not in relation["src_pids"]:
        return "amended answer_pid must identify the new provision"
    if normalized(span) not in normalized(corpus.passages[pid].content):
        return f"answer_span is not verbatim in content of {pid}"
    if not isinstance(draft.get("answers"), list) or not draft["answers"] or draft["answers"][0] != span:
        return "answers[0] must equal answer_span exactly"
    if item["qtype"] == "aggregate" and (draft.get("answer_all") is not True or len(draft["answers"]) > 4):
        return "aggregate requires answer_all=true and at most four components"
    return ""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--paths", nargs="+", type=Path)
    parser.add_argument("--output", type=Path, default=Path("data/qgen/generated.jsonl"))
    parser.add_argument("--prefix", default="s")
    args = parser.parse_args()
    config.load_env()
    deployment = os.getenv("VIHIPPO_QGEN_DEPLOYMENT") or os.environ["AZURE_OPENAI_DEPLOYMENT"]
    client = AzureOpenAI(azure_endpoint=os.environ["AZURE_OPENAI_ENDPOINT"],
                         api_version=os.environ["AZURE_OPENAI_API_VERSION"],
                         api_key=os.environ["AZURE_OPENAI_API_KEY"], max_retries=5)
    corpus = load_corpus(Path("data/corpus_flat"), reference_date="2026-12-03")
    path_files = args.paths or [Path("data/qgen/selected_paths.jsonl"), Path("data/qgen/reserve_paths.jsonl")]
    paths = [row for file in path_files for row in read_jsonl(file)]
    manifest = {r["doc_key"]: r for r in read_jsonl(Path("data/corpus_manifest.jsonl"))}
    db = sqlite3.connect("outputs/qgen_cache.sqlite", check_same_thread=False)
    db.execute("CREATE TABLE IF NOT EXISTS cache (key TEXT PRIMARY KEY, value TEXT NOT NULL)")
    db.commit()
    lock = threading.Lock()
    output = args.output
    completed = {r["seed_id"] for r in read_jsonl(output)} if output.exists() else set()
    print(f"deployment={deployment}; seeds={len(paths)}; remaining={len(paths) - len(completed)}", flush=True)

    def generate(index, item):
        seed_id = f"{args.prefix}{index:04d}"
        if seed_id in completed:
            return None
        evidence = [{"pid": p, "content": corpus.passages[p].content} for p in item["pids"]]
        context = {"qtype": item["qtype"], "hops": item["hops"], "documents": [manifest[k] for k in item["docs"]],
                   "relations": item.get("relations", [item.get("relation")]), "passages": evidence,
                   "allow_document_number": index % 10 < 3}
        prompt = json.dumps(context, ensure_ascii=False, sort_keys=True)
        feedback = ""
        attempts = []
        for _ in range(2):
            current = prompt + ("\nLỗi lần trước cần sửa: " + feedback if feedback else "")
            system = UNANSWERABLE_SYSTEM if item["qtype"] == "unanswerable" else SYSTEM
            key = hashlib.sha256((deployment + "\n" + system + "\n" + current).encode()).hexdigest()
            with lock:
                cached = db.execute("SELECT value FROM cache WHERE key=?", (key,)).fetchone()
            if cached:
                result = json.loads(cached[0])
            else:
                response = client.chat.completions.create(model=deployment, response_format={"type": "json_object"},
                    messages=[{"role": "system", "content": system}, {"role": "user", "content": current}])
                result = {"draft": json.loads(response.choices[0].message.content),
                          "usage": response.usage.model_dump() if response.usage else None}
                with lock:
                    db.execute("INSERT OR REPLACE INTO cache VALUES (?, ?)",
                               (key, json.dumps(result, ensure_ascii=False)))
                    db.commit()
            feedback = validate_span(result["draft"], item, corpus)
            attempts.append({"usage": result.get("usage"), "cache_hit": bool(cached), "error": feedback})
            if not feedback or feedback == "model_rejected":
                break
        return {"seed_id": seed_id, "seed": item, "draft": result["draft"], "attempts": attempts,
                "generation_status": "rejected" if feedback else "ok", "generation_error": feedback}

    with ThreadPoolExecutor(max_workers=4) as executor, output.open("a", encoding="utf-8") as out:
        futures = [executor.submit(generate, i, row) for i, row in enumerate(paths)]
        for future in as_completed(futures):
            try:
                result = future.result()
                if result is not None:
                    out.write(json.dumps(result, ensure_ascii=False) + "\n")
                    out.flush()
            except Exception as exc:  # noqa: BLE001
                print(f"Generation failed: {type(exc).__name__}: {exc}", flush=True)
    db.close()


if __name__ == "__main__":
    main()
