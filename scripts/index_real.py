"""Lập chỉ mục kho thật, checkpoint OpenIE theo từng lô 100 đoạn."""
from __future__ import annotations

import argparse
import threading
import time
from pathlib import Path

from vihippo import config
from vihippo.chunking import fixed_corpus
from vihippo.corpus import load_corpus


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("profile", choices=("v2", "orig", "v2-fixed"))
    args = parser.parse_args()
    from hipporag.preprocessing import Chunk

    from vihippo.engine import ViHippoRAG

    config.load_env()
    corpus = load_corpus(Path("data/corpus_flat"), reference_date="2026-12-03")
    if args.profile == "v2-fixed":
        corpus = fixed_corpus(corpus)
    engine = ViHippoRAG(corpus, profile=args.profile)
    infer = engine.openie._infer
    totals = {"prompt_tokens": 0, "completion_tokens": 0}
    lock = threading.Lock()

    def metered(*args, **kwargs):
        response, metadata, hit = infer(*args, **kwargs)
        if not hit:
            with lock:
                for key in totals:
                    totals[key] += metadata.get(key, 0) or 0
        return response, metadata, hit

    engine.openie._infer = metered
    chunks = [Chunk(content=p.content, metadata={"pid": p.pid}) for p in corpus.passage_list()]
    start = time.perf_counter()
    print(f"profile={args.profile} passages={len(chunks)}", flush=True)
    try:
        for n in range(0, len(chunks), 100):
            try:
                engine.pre_openie(chunks[n:n + 100])
            except RuntimeError as exc:
                if not str(exc).startswith("Offline OpenIE completed."):
                    raise
            print(f"OpenIE processed {min(n + 100, len(chunks))}/{len(chunks)}", flush=True)
        engine.index_corpus(yes=True)
    finally:
        print(f"Elapsed {time.perf_counter() - start:.1f}s; failures={len(engine.openie.failures)}; "
              f"calls={engine.openie.counts}; OpenIE usage={totals}", flush=True)


if __name__ == "__main__":
    main()
