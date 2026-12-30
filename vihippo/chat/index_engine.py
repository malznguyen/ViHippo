"""Lập chỉ mục bằng ViHippoRAG. Chỉ tiến trình job được gọi vào đây."""
from __future__ import annotations

import json
from pathlib import Path

from .errors import ChatError
from .ingest import INPUT_USD_PER_TOKEN
from .jobs import CostOverrun, JobContext, JobFailed, OpenIEFailed
from .paths import reference_date


def run_real_index(ctx: JobContext) -> None:
    from vihippo import config as C
    from vihippo.corpus import load_corpus

    from .azure import open_engine
    from .lean_store import AppendEmbeddingStore, lean_parquet_stores

    if not ctx.new_contents:
        raise OpenIEFailed()
    C.OUTPUT_DIR = ctx.index_partial
    C.REFERENCE_DATE = reference_date()
    corpus = load_corpus(ctx.corpus_partial, reference_date=C.REFERENCE_DATE)
    engine = None
    try:
        with lean_parquet_stores(AppendEmbeddingStore):
            engine = open_engine(corpus, ctx.index_partial)
        ctx.engine = engine
        _extract_and_index(engine, ctx)
    except ChatError as exc:
        raise JobFailed(str(exc)) from None
    except Exception:
        if engine is not None and ctx.engine is None:
            engine.close()
        raise


def _extract_and_index(engine, ctx: JobContext) -> None:
    from hipporag.utils.misc_utils import Chunk

    chunks = [Chunk(content=text, metadata={}) for text in ctx.new_contents]
    batch = 20
    done = 0
    for start in range(0, len(chunks), batch):
        piece = chunks[start:start + batch]
        try:
            engine.pre_openie(piece)
        except RuntimeError as exc:
            if not str(exc).startswith("Offline OpenIE completed."):
                raise
        done += len(piece)
        ctx.report("extract", done, len(chunks))
    if getattr(engine.openie, "failures", None):
        raise OpenIEFailed()
    _require_openie_state(engine, ctx.new_contents)
    extra = _new_embedding_usd(engine, ctx.new_contents)
    total = ctx.passage_usd + extra
    if total > ctx.approved_usd * 1.5 + 1e-9:
        raise CostOverrun(total)
    ctx.report("embed")
    engine.index_corpus(yes=True)
    ctx.report("graph")


def _require_openie_state(engine, contents: list[str]) -> None:
    from hipporag.utils.misc_utils import compute_mdhash_id

    path = Path(engine.openie_state_path)
    if not path.is_file():
        raise OpenIEFailed()
    state = json.loads(path.read_text(encoding="utf-8"))
    docs = state.get("docs") or []
    if isinstance(docs, dict):
        keys = set(docs)
    else:
        keys = {row.get("idx") for row in docs if isinstance(row, dict)}
    for text in contents:
        if compute_mdhash_id(text, prefix="chunk-") not in keys:
            raise OpenIEFailed()


def _new_embedding_usd(engine, contents: list[str]) -> float:
    from hipporag.utils.misc_utils import (
        compute_mdhash_id,
        extract_entity_nodes,
        flatten_facts,
        reformat_openie_results,
        text_processing,
    )

    from vihippo.retrievers.dense import token_counts

    keys = [compute_mdhash_id(text, prefix="chunk-") for text in contents]
    rows, missing = engine.load_existing_openie(keys)
    if missing:
        raise OpenIEFailed()
    _ner, triples = reformat_openie_results(rows)
    processed = [[text_processing(item) for item in row.triples] for row in triples.values()]
    entities, _chunk_entities = extract_entity_nodes(processed)
    facts = [str(fact) for fact in flatten_facts(processed)]
    known_entities = set(engine.entity_embedding_store.get_all_texts())
    known_facts = set(engine.fact_embedding_store.get_all_texts())
    fresh = [item for item in dict.fromkeys(entities) if item not in known_entities]
    fresh += [item for item in dict.fromkeys(facts) if item not in known_facts]
    fresh += [item for item in dict.fromkeys(contents)]
    if not fresh:
        return 0.0
    return sum(token_counts(fresh)) * INPUT_USD_PER_TOKEN
