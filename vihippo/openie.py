"""Bọc OpenIE: chịu biến thể JSON, retry không dùng cache và ghi nhận thất bại."""
from __future__ import annotations

import json
import logging
import threading
from pathlib import Path

from . import config as C

logger = logging.getLogger(__name__)


def parse_response(response, stage):
    """Đọc JSON trong văn bản/fence; danh sách rỗng hợp lệ, bộ ba sai cấu trúc bị bỏ."""
    if stage not in ("ner", "triples"):
        raise ValueError(f"unknown OpenIE stage {stage}")
    decoder = json.JSONDecoder()
    fields = ("named_entities", "entities") if stage == "ner" else ("triples", "triple_list", "triplets")
    for index, char in enumerate(response):
        if char not in "{[":
            continue
        try:
            value, _ = decoder.raw_decode(response[index:])
        except (ValueError, TypeError):
            continue
        if isinstance(value, dict):
            value = next((value[k] for k in fields if k in value), None)
        elif stage != "ner" or "{" in response[:index]:
            continue
        if not isinstance(value, list):
            continue
        if stage == "ner":
            if not all(isinstance(item, str) for item in value):
                raise ValueError("entities must be strings")
            return list(dict.fromkeys(value))
        return [list(item) for item in value if isinstance(item, (list, tuple)) and len(item) == 3
                and all(isinstance(x, str) for x in item)]
    raise ValueError(f"no valid {stage} JSON")


class ResilientOpenIE:
    def __init__(self, delegate, output_dir):
        self.delegate = delegate
        self.prompt_template_manager = delegate.prompt_template_manager
        self.llm_model = delegate.llm_model
        self.output_path = Path(output_dir) / "openie_failures.json"
        self.lock = threading.RLock()
        self.counts = {"cache_hit": 0, "cache_miss": 0}
        self.failures = {}
        if self.output_path.exists():
            self.failures = json.loads(self.output_path.read_text(encoding="utf-8")).get("chunks", {})
        delegate.ner = self.ner
        delegate.triple_extraction = self.triple_extraction

    def _infer(self, messages, kwargs, retry):
        try:
            if retry:
                uncached = getattr(self.llm_model, "infer_uncached", None)
                if uncached is not None:
                    message, metadata = uncached(messages=messages, **kwargs)
                else:
                    original = getattr(self.llm_model.infer, "__wrapped__", None)
                    if original is None:
                        raise RuntimeError("LLM does not expose an uncached infer method")
                    message, metadata = original(self.llm_model, messages=messages, **kwargs)
                hit = False
            else:
                message, metadata, hit = self.llm_model.infer(messages=messages, **kwargs)
            with self.lock:
                self.counts["cache_hit" if hit else "cache_miss"] += 1
            return message, dict(metadata), hit
        except Exception:
            with self.lock:
                self.counts["cache_miss"] += 1
            raise

    def _extract(self, chunk_id, stage, messages, max_tokens):
        kwargs = {"max_new_tokens": max_tokens}
        response_format = getattr(getattr(self.llm_model, "global_config", None), "response_format", None)
        if response_format is not None:
            kwargs["response_format"] = response_format
        response, metadata, error = "", {}, None
        for attempt in range(C.OPENIE_MAX_RETRIES + 1):
            try:
                response, metadata, hit = self._infer(messages, kwargs, retry=attempt > 0)
                value = parse_response(response, stage)
                metadata["cache_hit"] = hit
                return value, response, metadata
            except Exception as exc:  # noqa: BLE001 - provider and parse errors both need retries
                error = str(exc)
        with self.lock:
            self.failures[chunk_id] = {"stage": stage, "error": error}
        logger.warning("OpenIE failed for chunk %s (%s): %s", chunk_id, stage, error)
        return [], response, {"cache_hit": False, "openie_failure": error}

    def ner(self, chunk_key, passage):
        from hipporag.utils.misc_utils import NerRawOutput

        messages = self.prompt_template_manager.render(name="ner", passage=passage)
        values, response, meta = self._extract(chunk_key, "ner", messages, self.delegate.ner_max_tokens)
        if "openie_failure" not in meta:
            with self.lock:
                self.failures.pop(chunk_key, None)
        return NerRawOutput(chunk_id=chunk_key, response=response, unique_entities=values, metadata=meta)

    def triple_extraction(self, chunk_key, passage, named_entities):
        from hipporag.utils.misc_utils import TripleRawOutput

        with self.lock:
            ner_failed = self.failures.get(chunk_key, {}).get("stage") == "ner"
        if ner_failed:
            return TripleRawOutput(chunk_id=chunk_key, response="", triples=[], metadata={})
        messages = self.prompt_template_manager.render(name="triple_extraction", passage=passage,
                                                       named_entity_json=json.dumps({"named_entities": named_entities}))
        values, response, meta = self._extract(chunk_key, "triples", messages, self.delegate.triple_max_tokens)
        if "openie_failure" not in meta:
            with self.lock:
                self.failures.pop(chunk_key, None)
        return TripleRawOutput(chunk_id=chunk_key, response=response, triples=values, metadata=meta)

    def save_failures(self):
        self.output_path.parent.mkdir(parents=True, exist_ok=True)
        with self.lock:
            self.output_path.write_text(json.dumps({"count": len(self.failures), "chunks": self.failures},
                                                   ensure_ascii=False, indent=2), encoding="utf-8")

    def batch_openie(self, chunks):
        try:
            return self.delegate.batch_openie(chunks)
        finally:
            self.save_failures()
