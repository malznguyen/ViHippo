"""Rerank the held-out test set after dev tuning has been locked; no scoring."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

from scripts.prelabel_retrieval import (
    GROUPS,
    require_finished_index,
    require_fixed_filter_cache,
    run_questions,
    share_v2_filter_cache,
    use_query_cache,
)
from scripts.qgen.anchors import read_jsonl
from vihippo import config
from vihippo.eval.dataset import load_questions


def validate_lock(dataset, tuning, current, run=None):
    if tuning.get("split") != "dev" or tuning.get("dataset_sha256") != hashlib.sha256(dataset.read_bytes()).hexdigest():
        raise ValueError("dev tuning is missing or belongs to a different dataset")
    chosen = tuning["selected"]
    expected = (chosen["rrf_weight_dense"], chosen["validity_mode"], chosen["doc_seed_weight"])
    if current != expected:
        raise ValueError("lock selected dev parameters in configuration before running test")
    if run is not None:
        receipt = json.loads((run / "dev_lock.json").read_text(encoding="utf-8"))
        wanted = {"dataset_sha256": tuning["dataset_sha256"],
                  "tuning_sha256": hashlib.sha256((run / "dev_tuning.json").read_bytes()).hexdigest(),
                  "dev_ranks_sha256": hashlib.sha256((run / "dev_selected_ranks.jsonl").read_bytes()).hexdigest(),
                  "config_sha256": hashlib.sha256(Path("vihippo/config.py").read_bytes()).hexdigest()}
        if receipt != wanted:
            raise ValueError("dev lock receipt does not match the dataset, tuning, or config")
    return expected


def tuned_metadata(tuning, chosen):
    """Use JSON-compatible values so independent method groups share the same lock."""
    return {"dataset_sha256": tuning["dataset_sha256"], "dev_tuning": list(chosen)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--group", choices=("v2", "v2-fixed"), required=True)
    parser.add_argument("--dataset", type=Path, default=Path("data/viadmin_mhqa.jsonl"))
    parser.add_argument("--run", type=Path, default=Path("outputs/runs/real-reviewed"))
    args = parser.parse_args()
    require_finished_index("v2")
    if args.group == "v2-fixed":
        require_finished_index("v2-fixed-reuse")
    tuning = json.loads((args.run / "dev_tuning.json").read_text(encoding="utf-8"))
    chosen = validate_lock(args.dataset, tuning, (config.RRF_WEIGHT_DENSE, config.VALIDITY_MODE, config.DOC_SEED_WEIGHT),
                           run=args.run)
    questions = load_questions(args.dataset)
    test = [{"id": q.id, "question": q.question} for q in questions if q.split == "test"]
    if len(test) != 212:
        raise ValueError("expected 212 test questions")
    # Refuse to use a tuning result if the underlying default ranking file changed afterward.
    rank_path = args.run / "ranks.jsonl"
    if tuning.get("retrieval_sha256") != hashlib.sha256(rank_path.read_bytes()).hexdigest():
        raise ValueError("default retrieval ranks changed since dev tuning")
    rows = read_jsonl(rank_path)
    expected = {q.id for q in questions}
    for method in GROUPS[args.group]:
        if {r["id"] for r in rows if r["method"] == method} != expected:
            raise ValueError(f"default ranks incomplete for {method}")
    from vihippo.corpus import load_corpus
    from vihippo.engine import ViHippoRAG
    from vihippo.eval.runner import build_retrievers
    from vihippo.retrievers.dense import AzureEncoder

    config.load_env()
    corpus = load_corpus(Path("data/corpus_flat"), reference_date=config.REFERENCE_DATE)

    def no_index(*_args, **_kwargs):
        raise RuntimeError("test retrieval cannot rebuild an index")

    ViHippoRAG.index_corpus = no_index
    retrievers = build_retrievers(list(GROUPS[args.group]), corpus, yes=True)
    encoder = AzureEncoder(config.embedding_settings()[1])

    def cached_embeddings(texts):
        if encoder.missing(texts):
            raise RuntimeError("test query embedding cache miss; no paid call made")
        return encoder(texts)

    use_query_cache(retrievers, cached_embeddings)
    share_v2_filter_cache(retrievers)
    require_fixed_filter_cache(retrievers, profiles={"v2", "v2-fixed-reuse"})
    out = args.run / "tuned-test"
    out.mkdir(parents=True, exist_ok=True)
    metadata = tuned_metadata(tuning, chosen)
    meta_path = out / "meta.json"
    if meta_path.exists() and json.loads(meta_path.read_text(encoding="utf-8")) != metadata:
        raise ValueError("tuned test settings changed")
    meta_path.write_text(json.dumps(metadata, ensure_ascii=False, indent=2), encoding="utf-8")
    print("Dự toán truy xuất test: 0 lượt LLM, 0 token; 0 lượt embedding, 0 token; 0 USD (chỉ cache).", flush=True)
    errors = run_questions(test, retrievers, out)
    print(f"test count={len(test)} methods={len(retrievers)} errors={len(errors)}")
    return int(bool(errors))


if __name__ == "__main__":
    raise SystemExit(main())
