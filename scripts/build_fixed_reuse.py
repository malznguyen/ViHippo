"""Build fixed chunks from v2 OpenIE without new LLM calls or new phrase/fact embeddings."""
from __future__ import annotations

import json
import shutil
import time
from pathlib import Path

import numpy as np

from scripts.prelabel_retrieval import require_finished_index
from vihippo import config
from vihippo.chunking import fixed_corpus
from vihippo.corpus import load_corpus
from vihippo.fixed_reuse import inherit_openie, reuse_phrase_edges
from vihippo.retrievers.dense import AzureEncoder, token_counts


def main():
    require_finished_index("v2")
    from hipporag.utils.misc_utils import extract_entity_nodes, flatten_facts, text_processing

    from vihippo.engine import ViHippoRAG

    config.load_env()
    corpus = load_corpus(Path("data/corpus_flat"), reference_date="2026-12-03")
    fixed = fixed_corpus(corpus)
    source = ViHippoRAG(corpus, profile="v2")
    if not source._graph_state_available:
        raise RuntimeError("v2 graph is not available")
    source_rows, _ = source.load_existing_openie([])
    derived = inherit_openie(corpus, fixed, source_rows)
    source_triples = {tuple(t) for row in source_rows for t in row["extracted_triples"]}
    derived_triples = {tuple(t) for row in derived for t in row["extracted_triples"]}
    if source_triples != derived_triples:
        raise RuntimeError("derived OpenIE does not preserve the source triple set")
    triples = [[text_processing(t) for t in row["extracted_triples"]] for row in derived]
    entities, _ = extract_entity_nodes(triples)
    facts = [str(fact) for fact in flatten_facts(triples)]
    if (set(entities) - set(source.entity_embedding_store.get_all_texts())
            or set(facts) - set(source.fact_embedding_store.get_all_texts())):
        raise RuntimeError("v2 lacks entity/fact embeddings; refusing any extra embeddings")
    source_root = Path(source.global_config.save_dir)
    target_root = config.OUTPUT_DIR / "v2-fixed-reuse" / "sentence-v1" / "corpus-v2" / source_root.name
    if target_root.exists() and any(target_root.iterdir()):
        raise RuntimeError("reuse target already exists; refusing to overwrite or repeat paid work")
    texts = [row["passage"] for row in derived]
    cache = AzureEncoder(config.embedding_settings()[1])
    old_chunk_texts = set(source.chunk_embedding_store.get_all_texts())
    cached_texts = [text for text in texts if text in old_chunk_texts or cache._path(text).is_file()]
    pending = [text for text in texts if text not in set(cached_texts)]
    estimate_tokens = sum(token_counts(pending))
    estimate_calls = (len(pending) + 15) // 16
    estimate_usd = estimate_tokens * 0.13 / 1_000_000
    print(f"Trước khi gọi: LLM 0 lượt, 0 token vào/ra; embedding ước {estimate_calls} lượt, "
          f"{estimate_tokens} token vào, 0 token ra, ước {estimate_usd:.6f} USD. "
          f"Cache: {len(cached_texts)}; chưa tính retry.",
          flush=True)
    if estimate_usd > 3:
        raise RuntimeError("Ước tính vượt 3 USD; cần học viên phê duyệt trước khi chạy")
    prototype = ViHippoRAG(fixed, profile="v2-fixed-reuse")
    target_work = Path(prototype.working_dir)
    prototype.close()
    for name in ("entity", "fact"):
        source_file = Path(getattr(source, f"{name}_embedding_store").filename)
        target_file = target_work / f"{name}_embeddings" / f"vdb_{name}.parquet"
        target_file.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source_file, target_file)
    target = ViHippoRAG(fixed, profile="v2-fixed-reuse")
    target._openie_provenance = target._current_openie_provenance()
    target._save_openie_state(derived)
    allowed = set(pending)
    all_chunks = set(texts)
    usage = {"prompt_tokens": 0, "total_tokens": 0}

    def checked_encode(values, **kwargs):
        if any(value not in all_chunks for value in values):
            raise RuntimeError("attempted non-chunk embedding")
        if kwargs.get("norm", target.global_config.embedding_return_as_normalized) is not True:
            raise RuntimeError("cached embeddings require normalized output")
        missing = list(dict.fromkeys(value for value in values if value in allowed))
        fetched = {}
        if missing:
            before = cache.tokens
            fetched = dict(zip(missing, cache(missing), strict=True))
            used = cache.tokens - before
            usage["prompt_tokens"] += used
            usage["total_tokens"] += used
        vectors = []
        for value in values:
            if value in fetched:
                vectors.append(fetched[value])
            elif value in old_chunk_texts:
                vectors.append(source.chunk_embedding_store.get_embedding(source.chunk_embedding_store.text_to_hash_id[value]))
            else:
                vectors.append(np.load(cache._path(value), allow_pickle=False))
        return np.asarray(vectors)

    def no_openie(*_args, **_kwargs):
        raise RuntimeError("new OpenIE is prohibited in this ablation")

    target.embedding_model.batch_encode = checked_encode
    target.openie.batch_openie = no_openie
    target.add_synonymy_edges = lambda: None
    started = time.perf_counter()
    target.index_corpus(yes=True)
    reuse_phrase_edges(source.graph, target.graph)
    target.save_igraph()
    target.prepare_retrieval_objects()
    info = {"source_profile": "v2", "derived_profile": "v2-fixed-reuse", "chunks": len(fixed.passages),
            "unique_chunks": len(derived), "source_triples": len(source_triples), "derived_triples": len(derived_triples),
            "embedding_estimate_tokens": estimate_tokens, "embedding_estimate_usd": estimate_usd,
            "embedding_usage": usage, "embedding_usage_unknown_requests": cache.usage_unknown,
            "elapsed_seconds": round(time.perf_counter() - started, 3),
            "new_openie_calls": 0}
    (target_root / "reuse_metadata.json").write_text(json.dumps(info, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(info, ensure_ascii=False), flush=True)
    target.close()
    source.close()


if __name__ == "__main__":
    main()
