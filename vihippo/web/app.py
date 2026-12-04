"""Ứng dụng cục bộ: truy xuất ViHippo v2, trả lời có trích dẫn và giải thích."""
from __future__ import annotations

import json
import os
import threading
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

STATIC = Path(__file__).parent / "static"


class Query(BaseModel):
    question: str = Field(min_length=1, max_length=2000)


def estimate_query(question):
    """Conservative per-query planning estimate; provider retries may add cost."""
    from vihippo.retrievers.dense import token_counts

    query_tokens = token_counts([question])[0]
    llm_input = 20000 + query_tokens * 2
    llm_output = 8192
    embedding_tokens = query_tokens * 2
    price = (llm_input + 6 * llm_output + 0.13 * embedding_tokens) / 1_000_000
    return {"llm_calls": 2, "llm_input_tokens": llm_input, "llm_output_tokens": llm_output,
            "embedding_calls": 2, "embedding_input_tokens": embedding_tokens, "embedding_output_tokens": 0,
            "estimated_usd": round(price, 6)}


def _require_finished_index(profile: str, log_dir: Path | None = None) -> None:
    if log_dir is None:
        from vihippo import config
        log_dir = config.ROOT / "outputs"
    path = log_dir / f"index-real-{profile}.log"
    if not path.is_file():
        raise RuntimeError(f"{profile} indexing log is missing")
    log = path.read_text(encoding="utf-8", errors="replace")
    latest = log.rsplit(f"Starting {profile},", 1)
    if len(latest) != 2 or "Process exit: 0" not in latest[1]:
        raise RuntimeError(f"{profile} index has not finished successfully")


class RealService:
    def __init__(self):
        self.lock = threading.Lock()
        self.engine = None

    def ready(self):
        try:
            _require_finished_index("v2")
            return True
        except RuntimeError:
            return False

    def ask(self, question, estimate):
        if not self.ready():
            raise RuntimeError("Chỉ mục v2 chưa hoàn tất. Hãy thử lại khi quá trình lập chỉ mục kết thúc.")
        if estimate["estimated_usd"] > 3:
            raise RuntimeError("Dự toán vượt 3 USD. Cần học viên phê duyệt trước khi chạy.")
        from openai import AzureOpenAI

        from vihippo import config
        from vihippo.corpus import load_corpus
        from vihippo.engine import ViHippoRAG
        from vihippo.eval.qa import PromptCache, generate_answer
        from vihippo.retrievers.dense import AzureEncoder
        from vihippo.retrievers.hippo import retrieve_pipeline

        config.load_env()
        ledger = config.ROOT / "outputs" / "demo_budget.jsonl"
        ledger.parent.mkdir(parents=True, exist_ok=True)
        print(f"Trước khi gọi: {json.dumps(estimate, ensure_ascii=False)}", flush=True)
        with ledger.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(estimate, ensure_ascii=False) + "\n")
        with self.lock:
            if self.engine is None:
                corpus = load_corpus(config.CORPUS_DIR, reference_date=config.REFERENCE_DATE)
                engine = ViHippoRAG(corpus, profile="v2")
                if not engine._graph_state_available:
                    raise RuntimeError("Không tìm thấy chỉ mục v2 hoàn chỉnh; kiểm tra VIHIPPO_OUTPUT_DIR.")
                engine.prepare_retrieval_objects()
                encoder = AzureEncoder(config.embedding_settings()[1])
                engine.embedding_model.batch_encode = lambda texts, **_kwargs: encoder(
                    [texts] if isinstance(texts, str) else texts)
                self.engine = engine
            engine = self.engine
            trace = retrieve_pipeline(engine, question, "vihippo")
            top = trace.ranking[:5]
            passages = []
            for pid, _score in top:
                passage = engine.corpus.passages[pid]
                passages.append({"pid": pid, "citation": passage.citation, "content": passage.content,
                                 "status": passage.status, "status_note": passage.status_note,
                                 "superseded_note": passage.superseded_note})
            client = AzureOpenAI(azure_endpoint=os.environ["AZURE_OPENAI_ENDPOINT"],
                                 api_version=os.environ["AZURE_OPENAI_API_VERSION"],
                                 api_key=os.environ["AZURE_OPENAI_API_KEY"])

            def call(model, messages):
                response = client.chat.completions.create(model=model, messages=messages,
                                                          response_format={"type": "json_object"},
                                                          max_completion_tokens=4096)
                return response.choices[0].message.content

            # Share exact prompt/deployment entries with the reviewed QA run.
            cache = PromptCache(config.ROOT / "outputs" / "runs" / "real-reviewed" / "qa_cache.sqlite")
            try:
                answer = generate_answer(question, passages, call, cache,
                                         os.getenv("VIHIPPO_QA_DEPLOYMENT") or os.environ["AZURE_OPENAI_DEPLOYMENT"])
            finally:
                cache.close()
                client.close()
            def stage(ranking):
                return [{"pid": pid, "citation": engine.corpus.passages[pid].citation} for pid, _ in ranking[:5]]
            return {"answer": answer["answer"], "refused": answer["refused"], "citations": answer["citations"],
                    "explanation": answer["explanation"], "passages": passages,
                    "trace": {"doc_refs": trace.doc_refs,
                              "time_scope": {"kind": trace.time_scope.kind,
                                             "as_of": (trace.time_scope.as_of.isoformat()
                                                       if trace.time_scope.as_of else None),
                                             "evidence": trace.time_scope.evidence},
                              "seeds": trace.seeds[:10], "ppr": stage(trace.ppr_ranking),
                              "vector": stage(trace.vector_ranking), "rrf": stage(trace.fused_ranking),
                              "final": stage(trace.ranking)}}


def create_app(service=None):
    app = FastAPI(title="ViHippo", docs_url=None, redoc_url=None)
    app.mount("/static", StaticFiles(directory=STATIC), name="static")
    service = service or RealService()

    @app.get("/")
    def home():
        return FileResponse(STATIC / "index.html")

    @app.get("/api/status")
    def status():
        return {"ready": service.ready()}

    @app.post("/api/estimate")
    def estimate(query: Query):
        question = query.question.strip()
        if not question:
            raise HTTPException(422, "Hãy nhập câu hỏi.")
        return estimate_query(question)

    @app.post("/api/ask")
    def ask(query: Query):
        question = query.question.strip()
        if not question:
            raise HTTPException(422, "Hãy nhập câu hỏi.")
        estimate = estimate_query(question)
        try:
            return service.ask(question, estimate)
        except (RuntimeError, ValueError) as exc:
            raise HTTPException(503, str(exc)) from exc

    return app


app = create_app()
