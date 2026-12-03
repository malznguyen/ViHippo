"""Answer saved retrieval results and evaluate QA without running retrieval again."""
from __future__ import annotations

import hashlib
import json
import sqlite3
import time
from collections.abc import Callable
from pathlib import Path

QA_SYSTEM = """Bạn là trợ lý tra cứu văn bản hành chính. CHỈ dựa trên các đoạn được cung cấp.
Trả JSON gồm answer (ngắn, ưu tiên trích nguyên văn), citations (danh sách số thứ tự đoạn),
refused (boolean: true nếu không đủ căn cứ trả lời), explanation (tối đa hai câu).
Chỉ trích dẫn đoạn thực sự hỗ trợ; nêu rõ nếu đoạn cho thấy nội dung đã sửa đổi hoặc hết hiệu lực.
Không dùng kiến thức bên ngoài và không suy đoán. Nếu thiếu căn cứ, từ chối."""


def answer_prompt(question: str, passages: list[dict]) -> list[dict]:
    blocks = [f"[{i}] {p['citation']}\n{p['content']}" for i, p in enumerate(passages, 1)]
    return [{"role": "system", "content": QA_SYSTEM},
            {"role": "user", "content": "Các đoạn:\n\n" + "\n\n".join(blocks) + "\n\nCâu hỏi: " + question}]


def validate_answer(result: object, n_passages: int) -> dict:
    if not isinstance(result, dict):
        raise TypeError("QA response must be an object")
    if not isinstance(result.get("answer"), str) or not isinstance(result.get("refused"), bool):
        raise TypeError("QA response must include answer and refused")
    citations = result.get("citations")
    if (not isinstance(citations, list) or any(type(i) is not int or not 1 <= i <= n_passages for i in citations)
            or len(citations) != len(set(citations))):
        raise ValueError("invalid citation indices")
    if not isinstance(result.get("explanation"), str):
        raise TypeError("QA response must include explanation")
    return {key: result[key] for key in ("answer", "citations", "refused", "explanation")}


class PromptCache:
    """Cache validated JSON under the exact deployment and messages."""

    def __init__(self, path: Path):
        path.parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(path)
        self.db.execute("CREATE TABLE IF NOT EXISTS cache (key TEXT PRIMARY KEY, value TEXT NOT NULL)")

    def call(self, deployment: str, messages: list[dict], llm: Callable, validate: Callable) -> tuple[dict, bool, float]:
        key = hashlib.sha256(json.dumps([deployment, messages], ensure_ascii=False, sort_keys=True).encode()).hexdigest()
        found = self.db.execute("SELECT value FROM cache WHERE key=?", (key,)).fetchone()
        start = time.perf_counter()
        if found:
            return validate(json.loads(found[0])), True, 0.0
        raw = llm(deployment, messages)
        result = validate(json.loads(raw) if isinstance(raw, str) else raw)
        elapsed = (time.perf_counter() - start) * 1000
        self.db.execute("INSERT INTO cache VALUES (?, ?)", (key, json.dumps(result, ensure_ascii=False)))
        self.db.commit()
        return result, False, elapsed

    def close(self):
        self.db.close()


def generate_answer(question: str, passages: list[dict], llm: Callable, cache: PromptCache,
                    deployment: str) -> dict:
    passages = passages[:5]
    messages = answer_prompt(question, passages)
    result, hit, elapsed = cache.call(deployment, messages, llm, lambda value: validate_answer(value, len(passages)))
    return {**result, "cache_hit": hit, "generation_ms": elapsed}
