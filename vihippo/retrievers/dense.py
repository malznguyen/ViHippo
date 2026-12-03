"""Truy xuất vector (cosine) bằng sentence-transformers.

Mặc định cùng model embedding với ViHippo (`config.EMBEDDING_MODEL`) để so sánh công bằng.
Có thể truyền `encode` tự viết (dùng trong test, hoặc để gọi một dịch vụ embedding khác).
"""
from __future__ import annotations

import hashlib
import os
import re
from collections.abc import Callable, Sequence
from pathlib import Path

import numpy as np

from .. import config as C
from .base import top_k

Encoder = Callable[[Sequence[str]], np.ndarray]


def sentence_transformer_encoder(model_name: str = C.EMBEDDING_MODEL, batch_size: int = 16) -> Encoder:
    from sentence_transformers import SentenceTransformer  # nạp chậm: nặng, chỉ cần khi chạy thật

    model = SentenceTransformer(model_name)

    def encode(texts: Sequence[str]) -> np.ndarray:
        return model.encode(list(texts), batch_size=batch_size, normalize_embeddings=True, show_progress_bar=False)

    return encode


def token_counts(texts: Sequence[str]) -> list[int]:
    import tiktoken

    encoding = tiktoken.get_encoding("cl100k_base")
    return [len(encoding.encode(text, disallowed_special=())) for text in texts]


def validate_lengths(texts: Sequence[str]) -> list[int]:
    counts = token_counts(texts)
    too_long = sum(count > 8191 for count in counts)
    if too_long:
        raise ValueError(f"{too_long} chuỗi vượt giới hạn 8191 token embedding; không tự cắt nội dung")
    return counts


class AzureEncoder:
    def __init__(self, deployment: str, cache_dir: Path | None = None, batch_size: int = 16, client=None):
        self.deployment = deployment
        self.batch_size = batch_size
        endpoint = os.getenv("AZURE_OPENAI_EMBEDDING_ENDPOINT") or os.getenv("AZURE_OPENAI_ENDPOINT", "")
        version = os.getenv("AZURE_OPENAI_EMBEDDING_API_VERSION") or os.getenv("AZURE_OPENAI_API_VERSION")
        safe_name = re.sub(r"[^a-zA-Z0-9_.-]", "_", deployment)[:60] + "-" + hashlib.sha256(deployment.encode()).hexdigest()[:12]
        resource = hashlib.sha256(endpoint.encode()).hexdigest()[:12]
        self.cache_dir = (cache_dir or C.ROOT / "outputs" / "embed_cache") / f"{safe_name}-{resource}"
        self.client = client
        if self.client is None:
            from openai import AzureOpenAI

            self.client = AzureOpenAI(azure_endpoint=endpoint, api_version=version,
                                      api_key=os.getenv("AZURE_OPENAI_API_KEY"), max_retries=5)
        self.embedded = 0
        self.tokens = 0
        self.usage_unknown = 0
        self.requests = 0

    def _path(self, text: str) -> Path:
        return self.cache_dir / (hashlib.sha256(text.encode("utf-8")).hexdigest() + ".npy")

    def missing(self, texts: Sequence[str]) -> list[str]:
        return [text for text in dict.fromkeys(texts) if not self._path(text).is_file()]

    def __call__(self, texts: Sequence[str]) -> np.ndarray:
        texts = list(texts)
        if not texts:
            raise ValueError("embedding input is empty")
        missing = self.missing(texts)
        validate_lengths(missing)
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        for i in range(0, len(missing), self.batch_size):
            batch = missing[i:i + self.batch_size]
            response = self.client.embeddings.create(model=self.deployment, input=batch, encoding_format="float")
            self.requests += 1
            items = sorted(response.data, key=lambda item: item.index)
            if [item.index for item in items] != list(range(len(batch))):
                raise ValueError("Azure embedding response có thứ tự hoặc số lượng không hợp lệ")
            vectors = _unit_rows(np.asarray([item.embedding for item in items], dtype=np.float32))
            self.embedded += len(batch)
            used = getattr(getattr(response, "usage", None), "total_tokens", None)
            if used is None:
                self.usage_unknown += 1
            else:
                self.tokens += used
            for text, vector in zip(batch, vectors):
                np.save(self._path(text), vector, allow_pickle=False)
        return np.stack([np.load(self._path(text), allow_pickle=False) for text in texts])


def default_encoder() -> Encoder:
    provider, model = C.embedding_settings()
    return AzureEncoder(model) if provider == "azure" else sentence_transformer_encoder(model)


class DenseRetriever:
    name = "dense"

    def __init__(self, passages: dict[str, str], encode: Encoder | None = None):
        if not passages:
            raise ValueError("passages is empty")
        self.encode = encode or default_encoder()
        self.pids = list(passages)
        self.matrix = _unit_rows(np.asarray(self.encode([passages[pid] for pid in self.pids]), dtype=np.float32))

    def scores(self, question: str) -> dict[str, float]:
        query = _unit_rows(np.asarray(self.encode([question]), dtype=np.float32))[0]
        sims = self.matrix @ query
        return {pid: float(s) for pid, s in zip(self.pids, sims)}

    def retrieve(self, question: str, k: int) -> list[tuple[str, float]]:
        return top_k(self.scores(question), k)


def _unit_rows(matrix: np.ndarray) -> np.ndarray:
    norms = np.linalg.norm(matrix, axis=1, keepdims=True)
    return matrix / np.where(norms == 0, 1, norms)
