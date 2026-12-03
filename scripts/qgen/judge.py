"""Independently inspect automatically accepted drafts; never show generator reasoning."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sqlite3
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

from openai import AzureOpenAI

from vihippo import config
from vihippo.corpus import load_corpus

from .anchors import read_jsonl

SYSTEM = """Bạn là người phản biện dữ liệu hỏi đáp. Xem câu hỏi, đáp án và các đoạn được cung cấp.
Đánh giá độc lập: câu có rõ ràng, đáp án được chứng minh và mọi đoạn gold có cần thiết hay không?
Nếu câu không có đáp án, kiểm tra các đoạn tìm được có thực sự trả lời câu hỏi không.
Trả JSON với các trường boolean valid, answer_supported, needs_all_gold, ambiguous và chuỗi reason.
Không suy diễn ngoài dữ liệu. Đánh dấu không đạt khi chưa đủ căn cứ."""


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=Path, default=Path("data/qgen/auto_checked.jsonl"))
    parser.add_argument("--output", type=Path, default=Path("data/qgen/judge.jsonl"))
    args = parser.parse_args()
    config.load_env()
    deployment = os.getenv("VIHIPPO_JUDGE_DEPLOYMENT") or os.environ["AZURE_OPENAI_DEPLOYMENT"]
    client = AzureOpenAI(azure_endpoint=os.environ["AZURE_OPENAI_ENDPOINT"],
                         api_version=os.environ["AZURE_OPENAI_API_VERSION"],
                         api_key=os.environ["AZURE_OPENAI_API_KEY"], max_retries=5)
    corpus = load_corpus(Path("data/corpus_flat"), reference_date="2026-12-03")
    rows = [r for r in read_jsonl(args.input) if not r["flags"]]
    path = args.output
    done = {r["seed_id"] for r in read_jsonl(path)} if path.exists() else set()
    db = sqlite3.connect("outputs/qgen_cache.sqlite", check_same_thread=False)
    db.execute("CREATE TABLE IF NOT EXISTS cache (key TEXT PRIMARY KEY, value TEXT NOT NULL)")
    lock = threading.Lock()
    print(f"judge deployment={deployment}, planned={len(rows)}, remaining={len(rows) - len(done)}", flush=True)

    def evaluate(row):
        if row["seed_id"] in done:
            return None
        draft = row["draft"]
        pids = row["bm25_top20"][:10] if row["seed"]["qtype"] == "unanswerable" else draft["gold_pids"]
        evidence = [{"pid": pid, "content": corpus.passages[pid].content} for pid in pids]
        payload = {"question": draft["question"], "answers": draft["answers"], "qtype": row["seed"]["qtype"],
                   "passages": evidence}
        prompt = json.dumps(payload, ensure_ascii=False, sort_keys=True)
        key = hashlib.sha256((deployment + "\n" + SYSTEM + "\n" + prompt).encode()).hexdigest()
        with lock:
            cached = db.execute("SELECT value FROM cache WHERE key=?", (key,)).fetchone()
        if cached:
            data = json.loads(cached[0])
        else:
            response = client.chat.completions.create(model=deployment, response_format={"type": "json_object"},
                messages=[{"role": "system", "content": SYSTEM}, {"role": "user", "content": prompt}])
            result = json.loads(response.choices[0].message.content)
            fields = ("valid", "answer_supported", "needs_all_gold", "ambiguous")
            if not all(isinstance(result.get(field), bool) for field in fields) or not isinstance(result.get("reason"), str):
                raise ValueError("judge response is missing required fields")
            data = {"judgment": result, "usage": response.usage.model_dump() if response.usage else None}
            with lock:
                db.execute("INSERT OR REPLACE INTO cache VALUES (?, ?)", (key, json.dumps(data, ensure_ascii=False)))
                db.commit()
        return {"seed_id": row["seed_id"], "cache_hit": bool(cached), **data}

    with ThreadPoolExecutor(max_workers=4) as executor, path.open("a", encoding="utf-8") as out:
        futures = [executor.submit(evaluate, row) for row in rows]
        for future in as_completed(futures):
            try:
                result = future.result()
                if result:
                    out.write(json.dumps(result, ensure_ascii=False) + "\n")
                    out.flush()
            except Exception as exc:  # noqa: BLE001
                print(f"Judge failed: {type(exc).__name__}: {exc}", flush=True)
    db.close()


if __name__ == "__main__":
    main()
