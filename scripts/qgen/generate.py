"""Generate question drafts from sampled graph paths with a prompt-keyed cache."""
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

SYSTEM = """Bạn soạn câu hỏi cho người dùng hỏi phòng đào tạo. Chỉ dựa vào các đoạn và siêu dữ liệu cho sẵn.
Trả một đối tượng JSON gồm question, answers (1–3 cách trả lời ngắn trích từ đoạn), gold_pids,
reasoning (từng bước và pid), qtype, hops, as_of nếu có. Câu tự nhiên, không chép nguyên văn, không chứa
đáp án; chỉ nêu số ký hiệu văn bản khi được cho phép. Mọi gold pid phải cần thiết để trả lời. Với historical,
nêu mốc trước ngày có hiệu lực hoặc nêu 'trước khi sửa đổi'. Với unanswerable, hỏi hợp lý nhưng không thể
trả lời từ kho; answers là đáp án dự kiến để kiểm tra và gold_pids rỗng. Không suy đoán dữ kiện."""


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
        key = hashlib.sha256((deployment + "\n" + SYSTEM + "\n" + prompt).encode()).hexdigest()
        with lock:
            cached = db.execute("SELECT value FROM cache WHERE key=?", (key,)).fetchone()
        if cached:
            result = json.loads(cached[0])
        else:
            response = client.chat.completions.create(model=deployment, response_format={"type": "json_object"},
                messages=[{"role": "system", "content": SYSTEM}, {"role": "user", "content": prompt}])
            result = {"draft": json.loads(response.choices[0].message.content),
                      "usage": response.usage.model_dump() if response.usage else None}
            with lock:
                db.execute("INSERT OR REPLACE INTO cache VALUES (?, ?)", (key, json.dumps(result, ensure_ascii=False)))
                db.commit()
        return {"seed_id": seed_id, "seed": item, **result}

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
