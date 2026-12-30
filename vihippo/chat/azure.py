"""Dùng chỉ mục đã dựng với một Azure khác.

Chỉ mục ghi lại endpoint và deployment đã tạo ra nó, và HippoRAG từ chối mở nếu cấu hình lệch.
Ở đây engine được mở bằng đúng danh tính trong chỉ mục, rồi mọi lệnh gọi mô hình chuyển sang Azure trong .env.
Model chat đổi tự do. Model embedding phải cùng loại, nên lần đầu có đối chiếu vector của vài đoạn.

python -m vihippo.chat.azure — thử key, deployment chat và embedding trong .env.
"""
from __future__ import annotations

import hashlib
import json
import os
import sys
from copy import deepcopy
from pathlib import Path

from .bootstrap import _cosine, _force_utf8_stdio, azure_embed_fn, missing_env_names, stored_passages
from .errors import EMBEDDING_DIFFERENT, EMBEDDING_FAILED, ChatError
from .paths import app_dir, index_dir

CHECK_FILE = "embedding_check.json"
# Azure trả vector hơi khác nhau giữa các lần gọi cùng một model: đo trên chỉ mục này thấp nhất 0,992.
SAME_MODEL_COSINE = 0.98


def index_identity(root: Path) -> dict | None:
    """Manifest của chỉ mục có dữ liệu. Bỏ qua thư mục rỗng sinh ra khi mở bằng tên model khác."""
    found = [
        path for path in Path(root).rglob("index_manifest.json")
        if (path.parent / "graph.pickle").is_file()
    ]
    if len(found) != 1:
        return None
    return json.loads(found[0].read_text(encoding="utf-8"))


def index_config(manifest: dict, current):
    """Cấu hình hiện tại, nhưng mang danh tính của chỉ mục."""
    cfg = deepcopy(current)
    chat = manifest["openie"]["identity"]
    embedding = manifest["embedding"]
    cfg.llm_name = chat["model_name"]
    cfg.azure_endpoint = chat["azure_endpoint"]
    cfg.azure_api_version = chat["azure_api_version"]
    cfg.azure_chat_deployment = chat["azure_deployment"]
    cfg.temperature = chat["temperature"]
    cfg.embedding_model_name = embedding["model_name"]
    cfg.azure_embedding_endpoint = embedding["azure_endpoint"]
    cfg.azure_embedding_api_version = embedding["azure_api_version"]
    cfg.azure_embedding_deployment = embedding["azure_deployment"]
    return cfg


def _chat_target(cfg) -> tuple:
    return cfg.llm_name, cfg.azure_endpoint, cfg.azure_api_version, cfg.azure_chat_deployment, cfg.temperature


def _embedding_target(cfg) -> tuple:
    return (cfg.embedding_model_name, cfg.azure_embedding_endpoint, cfg.azure_embedding_api_version,
            cfg.azure_embedding_deployment)


def _uses_azure(manifest: dict | None, cfg) -> bool:
    if manifest is None or not cfg.azure_endpoint or not cfg.azure_embedding_endpoint:
        return False
    chat = (manifest.get("openie") or {}).get("identity") or {}
    return bool(chat.get("azure_endpoint") and (manifest.get("embedding") or {}).get("azure_endpoint"))


def open_engine(corpus, root: Path, *, calls_models: bool = True):
    """Mở engine trên chỉ mục ở root. calls_models=False khi việc cần làm không gọi mô hình."""
    from vihippo import engine as E

    manifest = index_identity(root)
    current = E.make_config() if manifest is not None else None
    if current is None or not _uses_azure(manifest, current):
        return E.ViHippoRAG(corpus, profile="v2")
    stored = index_config(manifest, current)
    same_chat = _chat_target(stored) == _chat_target(current)
    same_embedding = _embedding_target(stored) == _embedding_target(current)
    if same_chat and same_embedding:
        return E.ViHippoRAG(corpus, profile="v2")
    if calls_models and not same_embedding:
        check_embedding(root, stored, current)
    engine = E.ViHippoRAG(corpus, global_config=stored, profile="v2")
    if calls_models:
        try:
            _redirect(engine, current)
        except Exception:
            engine.close()
            raise
    return engine


def _redirect(engine, current) -> None:
    """Chuyển client sang Azure hiện tại. Giữ nguyên đối tượng vì OpenIE và bộ lọc đang trỏ vào nó."""
    cfg = deepcopy(engine.global_config)
    for name in ("llm_name", "azure_endpoint", "azure_api_version", "azure_chat_deployment", "temperature",
                 "embedding_model_name", "azure_embedding_endpoint", "azure_embedding_api_version",
                 "azure_embedding_deployment"):
        setattr(cfg, name, getattr(current, name))
    llm, embedding = engine.llm_model, engine.embedding_model
    new_llm = type(llm).from_experiment_config(cfg)
    try:
        new_embedding = type(embedding)(global_config=cfg, embedding_model_name=cfg.embedding_model_name)
    except Exception:
        new_llm.close()
        raise
    for old, new in ((llm, new_llm), (embedding, new_embedding)):
        old.close()
        vars(old).update(vars(new))


def same_embedding_model(root: Path, embed_fn) -> bool:
    stored = stored_passages(root)
    fresh = embed_fn([text for text, _ in stored])
    return len(fresh) == len(stored) and all(
        len(old) == len(new) and _cosine(old, new) >= SAME_MODEL_COSINE
        for (_, old), new in zip(stored, fresh)
    )


def check_embedding(root: Path, stored, current, embed_fn=None) -> None:
    """So vector của 5 đoạn với chỉ mục. Đạt thì ghi lại để không gọi Azure lần nữa."""
    key = hashlib.sha256(json.dumps([_embedding_target(stored), _embedding_target(current)]).encode()).hexdigest()
    marker = app_dir() / CHECK_FILE
    try:
        passed = json.loads(marker.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        passed = []
    if key in passed:
        return
    try:
        same = same_embedding_model(root, embed_fn or azure_embed_fn)
    except Exception:  # noqa: BLE001 — không để lộ endpoint trong thông điệp của SDK
        raise ChatError(EMBEDDING_FAILED) from None
    if not same:
        raise ChatError(EMBEDDING_DIFFERENT)
    marker.write_text(json.dumps([*passed, key]) + "\n", encoding="utf-8")


def _explain(exc: Exception) -> str:
    status = getattr(exc, "status_code", None)
    reason = {
        401: "key sai hoặc không thuộc endpoint này",
        403: "key không có quyền",
        404: "không có deployment tên này, hoặc sai endpoint hay API version",
        429: "hết hạn mức hoặc gọi quá nhanh",
    }.get(status, "không kết nối được, kiểm tra endpoint và mạng" if status is None else "Azure từ chối yêu cầu")
    code = getattr(exc, "code", None)
    return f"{reason} ({type(exc).__name__}{f', {status}' if status else ''}{f', {code}' if code else ''})"


def main() -> int:
    _force_utf8_stdio()
    from openai import AzureOpenAI

    from vihippo import config

    config.load_env()
    missing = [*missing_env_names(), *(["AZURE_OPENAI_API_KEY"] if not os.getenv("AZURE_OPENAI_API_KEY") else [])]
    if missing:
        print("Thiếu trong .env: " + ", ".join(missing))
        return 1
    failed = False
    names = dict.fromkeys([os.getenv("VIHIPPO_QA_DEPLOYMENT") or os.environ["AZURE_OPENAI_DEPLOYMENT"],
                           os.environ["AZURE_OPENAI_DEPLOYMENT"]])
    client = AzureOpenAI(azure_endpoint=os.environ["AZURE_OPENAI_ENDPOINT"],
                         api_version=os.environ["AZURE_OPENAI_API_VERSION"],
                         api_key=os.environ["AZURE_OPENAI_API_KEY"], max_retries=1)
    try:
        for name in names:
            try:
                client.chat.completions.create(
                    model=name, response_format={"type": "json_object"}, max_completion_tokens=1024,
                    messages=[{"role": "user", "content": 'Trả JSON {"ok": true}'}])
                print(f"Chat ({name}): được")
            except Exception as exc:  # noqa: BLE001
                failed = True
                print(f"Chat ({name}): lỗi, {_explain(exc)}")
    finally:
        client.close()
    root = index_dir()
    if root is None:
        print("Embedding: chưa thử được vì không thấy chỉ mục trong outputs/app")
        return 1
    try:
        if same_embedding_model(root, azure_embed_fn):
            print("Embedding: được, khớp với chỉ mục")
        else:
            failed = True
            print("Embedding: lỗi, khác model với chỉ mục. Cần text-embedding-3-large, 3072 chiều.")
    except Exception as exc:  # noqa: BLE001
        failed = True
        print(f"Embedding ({os.environ['AZURE_OPENAI_EMBEDDING_DEPLOYMENT']}): lỗi, {_explain(exc)}")
    print("Chưa dùng được, sửa .env rồi chạy lại." if failed else "Dùng được. Mở app bằng python -m vihippo.chat")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
