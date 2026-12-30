"""Xóa văn bản khỏi chỉ mục bằng bản delete của lớp cha. Không gọi mô hình."""
from __future__ import annotations

from .jobs import JobContext, JobFailed
from .paths import reference_date

DELETE_GRAPH = "Đồ thị còn nút văn bản tạm sau khi xóa. Văn bản vẫn còn trong kho."
DELETE_NETWORK = "Job xóa không được gọi mô hình. Văn bản vẫn còn trong kho."


def run_real_delete(ctx: JobContext) -> None:
    from hipporag import HippoRAG

    from vihippo import config as C
    from vihippo.corpus import load_corpus

    from .azure import open_engine
    from .lean_store import DeleteEmbeddingStore, lean_parquet_stores

    C.OUTPUT_DIR = ctx.index_partial
    C.REFERENCE_DATE = reference_date()
    corpus = load_corpus(ctx.corpus_partial, reference_date=C.REFERENCE_DATE)
    engine = None
    try:
        with lean_parquet_stores(DeleteEmbeddingStore):
            engine = open_engine(corpus, ctx.index_partial, calls_models=False)
        ctx.engine = engine
        _forbid_model_calls(engine)
        ctx.report("delete")
        HippoRAG.prepare_retrieval_objects(engine)
        HippoRAG.delete(engine, list(ctx.new_contents))
        _require_plain_graph(engine)
    except Exception:
        if engine is not None and ctx.engine is None:
            engine.close()
        raise


def verify_deleted_index(ctx: JobContext) -> None:
    from vihippo import config as C
    from vihippo.corpus import load_corpus

    from .azure import open_engine
    from .lean_store import lean_parquet_stores

    if ctx.engine is not None:
        ctx.engine.close()
        ctx.engine = None
    C.OUTPUT_DIR = ctx.index_partial
    C.REFERENCE_DATE = reference_date()
    corpus = load_corpus(ctx.corpus_partial, reference_date=C.REFERENCE_DATE)
    engine = None
    try:
        with lean_parquet_stores():
            engine = open_engine(corpus, ctx.index_partial, calls_models=False)
        _forbid_model_calls(engine)
        engine.prepare_retrieval_objects()
    finally:
        if engine is not None:
            engine.close()


def _forbid_model_calls(engine) -> None:
    def refuse(*_args, **_kwargs):
        raise JobFailed(DELETE_NETWORK)

    for owner, name in (
        (getattr(engine, "llm_model", None), "infer"),
        (getattr(engine, "embedding_model", None), "batch_encode"),
        (getattr(engine, "openie", None), "batch_openie"),
    ):
        if owner is not None and hasattr(owner, name):
            setattr(owner, name, refuse)
    extraction = getattr(engine, "extraction_llm", None)
    if extraction is not None and hasattr(extraction, "infer"):
        extraction.infer = refuse


def _require_plain_graph(engine) -> None:
    names = engine.graph.vs["name"] if engine.graph.vcount() else []
    if any(str(name).startswith("doc::") for name in names):
        raise JobFailed(DELETE_GRAPH)
