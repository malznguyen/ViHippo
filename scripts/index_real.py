"""Lập chỉ mục kho thật, checkpoint OpenIE theo từng lô 100 đoạn."""
from __future__ import annotations

import argparse
import json
import threading
import time
from datetime import datetime, timedelta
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
    rate_events = []
    rate_lock = threading.Lock()

    def observe_response(response):
        if response.status_code == 429:
            with rate_lock:
                rate_events.append(time.monotonic())

    client = engine.openie.llm_model.openai_client
    client._client.event_hooks["response"].append(observe_response)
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
    existing = 0
    state_path = Path(engine.openie_state_path)
    if state_path.exists():
        existing = len(json.loads(state_path.read_text(encoding="utf-8"))["docs"])
    last_reduction = 0.0
    print(f"profile={args.profile} passages={len(chunks)}", flush=True)
    try:
        for n in range(0, len(chunks), 100):
            try:
                engine.pre_openie(chunks[n:n + 100])
            except RuntimeError as exc:
                if not str(exc).startswith("Offline OpenIE completed."):
                    raise
            done = min(n + 100, len(chunks))
            elapsed = time.perf_counter() - start
            rate = max(0, done - existing) * 60 / max(elapsed, 0.001)
            eta = (datetime.now() + timedelta(minutes=(len(chunks) - done) / rate)).isoformat(
                timespec="seconds") if rate else "unknown"
            now = time.monotonic()
            with rate_lock:
                rate_events[:] = [t for t in rate_events if now - t <= 300]
                if len(rate_events) > 5 and now - last_reduction >= 300:
                    engine.openie.delegate.max_workers = max(1, engine.openie.delegate.max_workers // 2)
                    last_reduction = now
                    print(f"429 count={len(rate_events)} workers reduced to {engine.openie.delegate.max_workers}",
                          flush=True)
                    rate_events.clear()
            print(f"{datetime.now().isoformat(timespec='seconds')} OpenIE processed {done}/{len(chunks)}; "
                  f"workers={engine.openie.delegate.max_workers}; rate={rate:.2f}/min; ETA={eta}", flush=True)
        engine.index_corpus(yes=True)
    finally:
        print(f"Elapsed {time.perf_counter() - start:.1f}s; failures={len(engine.openie.failures)}; "
              f"calls={engine.openie.counts}; OpenIE usage={totals}", flush=True)


if __name__ == "__main__":
    main()
