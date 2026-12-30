"""Service chat thật: nạp engine lười, viết lại câu hỏi, truy xuất, trả lời."""
from __future__ import annotations

import json
import logging
import os
import threading
import traceback
from datetime import datetime, timezone
from typing import Protocol

from .context import build_sources
from .errors import INDEX_MISMATCH, LOAD_FAILED, MISSING_INDEX, ChatError
from .lean_store import lean_parquet_stores
from .library import Library
from .paths import app_dir, index_dir

log = logging.getLogger("vihippo.chat")

REWRITE_SYSTEM = """Bạn viết lại câu hỏi theo hội thoại trước đó.
Giữ nguyên số hiệu, ngày tháng và tên riêng.
Nếu câu hỏi đã độc lập, trả nguyên văn.
Trả JSON gồm một trường question."""


# Nối sau câu hỏi vì prompt trả lời dùng chung với phần đánh giá của đề án, không sửa ở đó.
ANSWER_NOTE = """

Lưu ý khi trả lời: nếu một điều liệt kê nhiều điều kiện, hồ sơ, trường hợp hoặc bước thì nêu đủ các khoản liên quan, \
không chỉ khoản đầu. Dòng "Áp dụng cho" cho biết quy định của trường nào; nếu là trường thành viên thì phải nói rõ tên \
trường đó trong answer, không viết như quy định chung."""


class ChatService(Protocol):
    fake: bool

    def status(self) -> dict: ...

    def answer(self, question: str, history: list[tuple[str, str]], on_stage, school: str | None = None) -> dict: ...


def _now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


class RealService:
    """Nạp engine khi có câu hỏi. Không bao giờ giữ hai engine cùng lúc."""

    fake = False

    def __init__(
        self,
        library: Library,
        *,
        engine_factory=None,
        rewrite=None,
        retrieve=None,
        generate=None,
    ):
        self.library = library
        self._engine_factory = engine_factory or self._default_engine
        self._rewrite = rewrite or self._default_rewrite
        self._retrieve = retrieve or self._default_retrieve
        self._generate = generate or self._default_generate
        self._lock = threading.Lock()
        self._engine = None
        self._injected = engine_factory is not None
        self._state = "cold" if self._injected or index_dir() is not None else "missing"
        self._detail = None
        self.engine_loads = 0
        self.live_engines = 0
        self.max_live_engines = 0

    def status(self) -> dict:
        state = self._state
        if state == "cold" and not self._injected and index_dir() is None:
            state = "missing"
        detail = self._detail if state in {"error", "mismatch"} else None
        return {
            "engine": state,
            "engine_detail": detail,
            "reference_date": self.library.ref_date,
            "document_count": self.library.document_count(),
            "fake": False,
        }

    def close(self) -> None:
        with self._lock:
            self._drop_engine()
            if self._state not in {"missing", "mismatch"}:
                self._state = "cold" if self._injected or index_dir() is not None else "missing"
                self._detail = None

    def begin_indexing(self) -> None:
        if self._state == "indexing":
            return
        self.close()
        self._state = "indexing"

    def release_indexing(self) -> None:
        if self._state != "indexing":
            return
        self._state = "cold" if self._injected or index_dir() is not None else "missing"
        self._detail = None

    def answer(self, question: str, history: list[tuple[str, str]], on_stage, school: str | None = None) -> dict:
        if self._state == "mismatch":
            raise ChatError(INDEX_MISMATCH)
        if index_dir() is None and self._engine_factory is self._default_engine:
            raise ChatError(MISSING_INDEX)
        standalone = None
        if history:
            on_stage("rewriting")
            standalone = self._rewrite_or_original(question, history, school)
        query = standalone or question
        if self._engine is None or self._state != "ready":
            on_stage("loading")
        with self._lock:
            engine = self._ensure_engine()
            on_stage("retrieving")
            trace = self._retrieve(engine, query)
        on_stage("answering")
        passages, sources = self._passages(trace, school)
        result = self._generate(query, passages)
        cited = set(result.get("citations") or [])
        for src in sources:
            src["cited"] = src["n"] in cited
        scope = getattr(trace, "time_scope", None)
        return {
            "role": "assistant",
            "content": result["answer"],
            "refused": bool(result["refused"]),
            "explanation": result.get("explanation") or "",
            "standalone_question": standalone,
            "sources": sources,
            "time_scope": {
                "kind": getattr(scope, "kind", "current"),
                "as_of": scope.as_of.isoformat() if scope is not None and getattr(scope, "as_of", None) else None,
            },
            "school": school,
            "created_at": _now(),
        }

    def _rewrite_or_original(self, question: str, history: list[tuple[str, str]], school: str | None = None) -> str:
        scope = {"school": school} if school else {}
        try:
            rewritten = self._rewrite(question, history[-3:], **scope)
        except Exception:  # noqa: BLE001 — viết lại lỗi thì dùng câu gốc
            return question
        text = (rewritten or "").strip()
        return text or question

    def _ensure_engine(self):
        if self._state == "mismatch":
            raise ChatError(INDEX_MISMATCH)
        if self._engine is not None and self._state == "ready":
            return self._engine
        self._drop_engine()
        self._state = "loading"
        self._detail = None
        try:
            engine = self._engine_factory()
        except ChatError as exc:
            self._state = "error"
            self._detail = str(exc)
            raise
        except Exception as exc:  # noqa: BLE001 — phân loại mismatch hoặc lỗi nạp
            _log_original(exc)
            if _is_mismatch(exc):
                self._state = "mismatch"
                self._detail = INDEX_MISMATCH
                raise ChatError(INDEX_MISMATCH) from None
            self._state = "error"
            self._detail = LOAD_FAILED
            raise ChatError(LOAD_FAILED) from None
        self._engine = engine
        self.engine_loads += 1
        self.live_engines = 1
        self.max_live_engines = max(self.max_live_engines, self.live_engines)
        self._state = "ready"
        return engine

    def _drop_engine(self) -> None:
        engine = self._engine
        self._engine = None
        self.live_engines = 0
        closer = getattr(engine, "close", None)
        if callable(closer):
            closer()

    def _passages(self, trace, school: str | None = None) -> tuple[list[dict], list[dict]]:
        ranking = list(getattr(trace, "ranking", []) or [])
        return build_sources(self.library, ranking, getattr(trace, "statuses", {}) or {}, school)

    def _default_engine(self):
        from vihippo import config
        from vihippo.corpus import load_corpus
        from vihippo.retrievers.dense import AzureEncoder

        from .azure import open_engine

        root = index_dir()
        if root is None:
            raise RuntimeError("Chỉ mục chưa sẵn sàng.")
        config.load_env()
        config.OUTPUT_DIR = root
        config.REFERENCE_DATE = self.library.ref_date
        corpus = load_corpus(self.library.corpus_path, reference_date=self.library.ref_date)
        engine = None
        try:
            with lean_parquet_stores():
                engine = open_engine(corpus, root)
            if not engine._graph_state_available:
                raise ChatError("Không tìm thấy chỉ mục hoàn chỉnh.")
            engine.prepare_retrieval_objects()
            encoder = AzureEncoder(config.embedding_settings()[1], cache_dir=app_dir() / "embed_cache")
            engine.embedding_model.batch_encode = lambda texts, **_kwargs: encoder(
                [texts] if isinstance(texts, str) else texts
            )
            return engine
        except Exception:
            closer = getattr(engine, "close", None)
            if callable(closer):
                closer()
            raise

    def _default_retrieve(self, engine, question: str):
        from vihippo.retrievers.hippo import retrieve_pipeline

        return retrieve_pipeline(engine, question, "vihippo")

    def _default_rewrite(self, question: str, history: list[tuple[str, str]], school: str | None = None) -> str:
        lines = []
        for user, assistant in history:
            lines.append(f"Người dùng: {user}")
            lines.append(f"Trợ lý: {assistant}")
        if school:
            lines.append(f"Trường đang chọn: {school}. Câu hỏi mới không nêu trường thì hiểu là hỏi về trường này, "
                         "kể cả khi hội thoại trước nói về trường khác.")
        prompt = "\n".join(lines) + f"\nCâu hỏi mới: {question}"
        raw = self._chat(REWRITE_SYSTEM, prompt)
        data = json.loads(raw) if isinstance(raw, str) else raw
        return str(data.get("question") or "").strip()

    def _default_generate(self, question: str, passages: list[dict]) -> dict:
        from openai import AzureOpenAI

        from vihippo import config
        from vihippo.eval.qa import PromptCache, generate_answer

        config.load_env()
        deployment = os.getenv("VIHIPPO_QA_DEPLOYMENT") or os.environ["AZURE_OPENAI_DEPLOYMENT"]
        client = AzureOpenAI(
            azure_endpoint=os.environ["AZURE_OPENAI_ENDPOINT"],
            api_version=os.environ["AZURE_OPENAI_API_VERSION"],
            api_key=os.environ["AZURE_OPENAI_API_KEY"],
        )

        def call(model, messages):
            response = client.chat.completions.create(
                model=model,
                messages=messages,
                response_format={"type": "json_object"},
                max_completion_tokens=4096,
            )
            return response.choices[0].message.content

        cache = PromptCache(app_dir() / "qa_cache.sqlite")
        try:
            return generate_answer(question + ANSWER_NOTE, passages, call, cache, deployment)
        finally:
            cache.close()
            client.close()

    def _chat(self, system: str, user: str) -> str:
        from openai import AzureOpenAI

        from vihippo import config

        config.load_env()
        client = AzureOpenAI(
            azure_endpoint=os.environ["AZURE_OPENAI_ENDPOINT"],
            api_version=os.environ["AZURE_OPENAI_API_VERSION"],
            api_key=os.environ["AZURE_OPENAI_API_KEY"],
        )
        try:
            response = client.chat.completions.create(
                model=os.getenv("VIHIPPO_QA_DEPLOYMENT") or os.environ["AZURE_OPENAI_DEPLOYMENT"],
                messages=[{"role": "system", "content": system}, {"role": "user", "content": user}],
                response_format={"type": "json_object"},
                max_completion_tokens=1024,
            )
            return response.choices[0].message.content or ""
        finally:
            client.close()


class MissingEngineService:
    """Giữ cho test cũ: chưa có chỉ mục, thư viện vẫn đọc được."""

    fake = False

    def __init__(self, library):
        self.library = library

    def status(self) -> dict:
        return {
            "engine": "missing",
            "reference_date": self.library.ref_date,
            "document_count": self.library.document_count(),
            "fake": False,
        }

    def answer(self, question: str, history: list[tuple[str, str]], on_stage) -> dict:
        raise ChatError(MISSING_INDEX)


def _log_original(exc: BaseException) -> None:
    frames = traceback.extract_tb(exc.__traceback__)
    last = frames[-1] if frames else None
    where = f"{last.filename}:{last.lineno}" if last is not None else "unknown"
    log.error("chat failure type=%s at %s", type(exc).__name__, where)


def _is_mismatch(exc: BaseException) -> bool:
    current: BaseException | None = exc
    seen: set[int] = set()
    while current is not None and id(current) not in seen:
        if type(current).__name__ == "StateConsistencyError":
            return True
        seen.add(id(current))
        current = current.__cause__ or current.__context__
    return False
