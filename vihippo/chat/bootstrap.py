"""Tạo bản sao chỉ mục cho app. Không ghi vào thư mục nghiên cứu."""
from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
from pathlib import Path

import numpy as np

from .paths import ROOT, app_dir

SOURCE_CORPUS = ROOT / "data" / "corpus_flat"
SOURCE_INDEX = ROOT / "outputs" / "hipporag-real" / "v2"
GEN_NAME = "gen-0001"
COSINE_MIN = 0.999
PASSAGE_COUNT = 5
REBIND_FILES = {"index_manifest.json", "openie_state.json"}
REQUIRED_ENV = (
    "AZURE_OPENAI_ENDPOINT",
    "AZURE_OPENAI_DEPLOYMENT",
    "AZURE_OPENAI_API_VERSION",
    "AZURE_OPENAI_EMBEDDING_DEPLOYMENT",
)


class BootstrapError(RuntimeError):
    pass


def _copy_tree(src: Path, dst: Path) -> None:
    dst.mkdir(parents=True, exist_ok=True)
    for item in src.iterdir():
        if item.name.endswith(".lock"):
            continue
        target = dst / item.name
        if item.is_dir():
            _copy_tree(item, target)
        else:
            shutil.copy2(item, target)


def _find_one(root: Path, name: str) -> Path:
    found = list(root.rglob(name))
    if len(found) != 1:
        raise BootstrapError(f"Cần đúng một file {name} trong chỉ mục.")
    return found[0]


def _load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _write_json(path: Path, data: dict) -> None:
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _endpoints(manifest: dict, state: dict) -> dict[str, str | None]:
    provenance = state.get("provenance") or {}
    return {
        "embedding": (manifest.get("embedding") or {}).get("azure_endpoint"),
        "chat": ((manifest.get("openie") or {}).get("identity") or {}).get("azure_endpoint"),
        "producer": ((manifest.get("openie") or {}).get("producer") or {}).get("endpoint"),
        "state_chat": ((provenance.get("identity") or {}).get("azure_endpoint")),
        "state_producer": ((provenance.get("producer") or {}).get("endpoint")),
    }


def current_endpoints() -> dict[str, str]:
    chat = os.getenv("AZURE_OPENAI_ENDPOINT") or ""
    embed = os.getenv("AZURE_OPENAI_EMBEDDING_ENDPOINT") or chat
    return {"embedding": embed, "chat": chat}


def missing_env_names() -> list[str]:
    missing = [name for name in REQUIRED_ENV if not (os.getenv(name) or "").strip()]
    return missing


def _manifest_provider(provider: str) -> str:
    return "openai" if provider == "azure" else provider


def expected_identity() -> dict:
    from vihippo import config

    provider, deployment = config.embedding_settings()
    chat_deployment = os.getenv("AZURE_OPENAI_DEPLOYMENT") or ""
    version = os.getenv("AZURE_OPENAI_API_VERSION") or ""
    embed_version = os.getenv("AZURE_OPENAI_EMBEDDING_API_VERSION") or version
    return {
        "embedding_provider": _manifest_provider(provider),
        "embedding_deployment": deployment,
        "embedding_api_version": embed_version,
        "chat_deployment": chat_deployment,
        "chat_api_version": version,
    }


def _check_identity(manifest: dict, expected: dict) -> None:
    embedding = manifest.get("embedding") or {}
    identity = (manifest.get("openie") or {}).get("identity") or {}
    checks = [
        (embedding.get("provider"), expected.get("embedding_provider"), "provider embedding"),
        (embedding.get("azure_deployment"), expected.get("embedding_deployment"), "deployment embedding"),
        (embedding.get("azure_api_version"), expected.get("embedding_api_version"), "API version embedding"),
        (identity.get("azure_deployment"), expected.get("chat_deployment"), "deployment chat"),
        (identity.get("azure_api_version"), expected.get("chat_api_version"), "API version chat"),
    ]
    for got, want, label in checks:
        if not got or not want or got != want:
            raise BootstrapError(f"Chỉ mục không khớp cấu hình hiện tại ở {label}.")


def _endpoint_mismatch(manifest: dict, state: dict) -> bool:
    wanted = current_endpoints()
    found = _endpoints(manifest, state)
    if not wanted["embedding"] or not wanted["chat"]:
        return True
    return (
        found["embedding"] != wanted["embedding"]
        or found["chat"] != wanted["chat"]
        or found["producer"] != wanted["chat"]
        or found["state_chat"] != wanted["chat"]
        or found["state_producer"] != wanted["chat"]
    )


def _spread_indices(total: int, count: int = PASSAGE_COUNT) -> list[int]:
    if total < count:
        raise BootstrapError("Chỉ mục không đủ 5 đoạn để đối chiếu vector.")
    if count == 1:
        return [0]
    return [round(i * (total - 1) / (count - 1)) for i in range(count)]


def stored_passages(index_root: Path, limit: int = PASSAGE_COUNT) -> list[tuple[str, np.ndarray]]:
    import pyarrow.parquet as pq

    parquet = next(index_root.rglob("vdb_chunk.parquet"), None)
    if parquet is None:
        raise BootstrapError("Không thấy vector đoạn trong chỉ mục.")
    parquet_file = pq.ParquetFile(parquet)
    wanted = _spread_indices(parquet_file.metadata.num_rows, limit)
    needed = set(wanted)
    found: dict[int, tuple[str, np.ndarray]] = {}
    offset = 0
    for group in range(parquet_file.metadata.num_row_groups):
        rows = parquet_file.metadata.row_group(group).num_rows
        group_ids = [idx for idx in wanted if offset <= idx < offset + rows]
        if group_ids:
            table = parquet_file.read_row_group(group, columns=["content", "embedding"])
            local = {idx - offset for idx in group_ids}
            for i in range(table.num_rows):
                if i not in local:
                    continue
                content = table.column("content")[i].as_py()
                embedding = np.asarray(table.column("embedding")[i].as_py(), dtype=np.float32)
                found[offset + i] = (str(content), embedding)
        offset += rows
        if len(found) == len(needed):
            break
    if len(found) != len(needed):
        raise BootstrapError("Không đọc đủ 5 đoạn để đối chiếu vector.")
    return [found[idx] for idx in wanted]


def estimate_tokens(texts: list[str]) -> int:
    try:
        from vihippo.retrievers.dense import token_counts

        return int(sum(token_counts(texts)))
    except Exception:  # noqa: BLE001 — thiếu tiktoken thì ước tính theo độ dài
        return sum(max(1, len(text) // 4) for text in texts)


def _cosine(a: np.ndarray, b: np.ndarray) -> float:
    denom = float(np.linalg.norm(a) * np.linalg.norm(b))
    if denom == 0:
        return 0.0
    return float(np.dot(a, b) / denom)


def verify_vectors(index_root: Path, embed_fn) -> list[float]:
    stored = stored_passages(index_root)
    fresh = embed_fn([text for text, _ in stored])
    if len(fresh) != len(stored):
        raise BootstrapError("Số vector đối chiếu không khớp.")
    scores = []
    for (_, old), new in zip(stored, fresh):
        scores.append(_cosine(old, np.asarray(new, dtype=np.float32)))
    for i, score in enumerate(scores, 1):
        print(f"Cosine đoạn {i}: {score:.6f}")
    print(f"Cosine nhỏ nhất: {min(scores):.6f}")
    if min(scores) < COSINE_MIN:
        raise BootstrapError("Vector hiện tại không khớp chỉ mục đã lưu.")
    return scores


def _rewrite_endpoints(index_root: Path) -> tuple[dict, dict, dict, dict]:
    manifest_path = _find_one(index_root, "index_manifest.json")
    state_path = _find_one(index_root, "openie_state.json")
    before_manifest = _load(manifest_path)
    before_state = _load(state_path)
    manifest = json.loads(json.dumps(before_manifest))
    state = json.loads(json.dumps(before_state))
    endpoints = current_endpoints()
    manifest.setdefault("embedding", {})["azure_endpoint"] = endpoints["embedding"]
    manifest.setdefault("openie", {}).setdefault("identity", {})["azure_endpoint"] = endpoints["chat"]
    manifest["openie"].setdefault("producer", {})["endpoint"] = endpoints["chat"]
    provenance = state.setdefault("provenance", {})
    provenance.setdefault("identity", {})["azure_endpoint"] = endpoints["chat"]
    provenance.setdefault("producer", {})["endpoint"] = endpoints["chat"]
    _write_json(manifest_path, manifest)
    _write_json(state_path, state)
    return before_manifest, _load(manifest_path), before_state, _load(state_path)


def endpoint_change_paths(before: dict, after: dict, prefix: str = "") -> list[str]:
    if type(before) is not type(after):
        return [prefix or "$"]
    if isinstance(before, dict):
        paths = []
        keys = set(before) | set(after)
        for key in sorted(keys):
            path = f"{prefix}.{key}" if prefix else str(key)
            if key not in before or key not in after:
                paths.append(path)
            else:
                paths.extend(endpoint_change_paths(before[key], after[key], path))
        return paths
    if isinstance(before, list):
        if before != after:
            return [prefix or "$"]
        return []
    if before != after:
        return [prefix or "$"]
    return []


ALLOWED_ENDPOINT_PATHS = {
    "embedding.azure_endpoint",
    "openie.identity.azure_endpoint",
    "openie.producer.endpoint",
    "provenance.identity.azure_endpoint",
    "provenance.producer.endpoint",
}


def _assert_only_endpoints_changed(before_manifest, after_manifest, before_state, after_state) -> None:
    changed = set(endpoint_change_paths(before_manifest, after_manifest)) | set(
        endpoint_change_paths(before_state, after_state)
    )
    if changed - ALLOWED_ENDPOINT_PATHS:
        raise BootstrapError("Rebind đã đổi trường ngoài endpoint.")
    if not changed:
        raise BootstrapError("Rebind không đổi trường endpoint.")


def _tree_sizes(root: Path) -> dict[str, int]:
    out = {}
    if not root.is_dir():
        return out
    for path in root.rglob("*"):
        if path.is_file() and not path.name.endswith(".lock"):
            out[str(path.relative_to(root)).replace("\\", "/")] = path.stat().st_size
    return out


def _source_bytes(corpus_src: Path, index_src: Path) -> int:
    total = 0
    for path in list(corpus_src.glob("*.txt")) + [p for p in index_src.rglob("*") if p.is_file() and not p.name.endswith(".lock")]:
        total += path.stat().st_size
    return total


def _require_space(dest: Path, needed: int) -> None:
    probe = dest if dest.exists() else dest.parent
    probe.mkdir(parents=True, exist_ok=True)
    free = shutil.disk_usage(probe).free
    if free < needed:
        raise BootstrapError("Không đủ dung lượng trống để sao chép chỉ mục.")


def _safe_remove_partial(path: Path, parent: Path) -> None:
    resolved = path.resolve()
    root = parent.resolve()
    if resolved.parent != root or not resolved.name.endswith(".partial"):
        raise BootstrapError("Từ chối xóa thư mục ngoài phạm vi bản sao tạm.")
    if resolved.is_dir():
        shutil.rmtree(resolved)


def current_generation(dest: Path) -> str | None:
    current = dest / "current.json"
    if not current.is_file():
        return None
    try:
        data = json.loads(current.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    generation = data.get("generation")
    corpus = data.get("corpus")
    index = data.get("index")
    if not generation or not corpus or not index:
        return None
    corpus_path = Path(corpus) if Path(corpus).is_absolute() else dest / corpus
    index_path = Path(index) if Path(index).is_absolute() else dest / index
    if corpus_path.is_dir() and index_path.is_dir():
        return str(generation)
    return None


def _write_current(dest: Path) -> None:
    payload = {
        "generation": GEN_NAME,
        "corpus": f"corpus/{GEN_NAME}",
        "index": f"index/{GEN_NAME}",
    }
    tmp = dest / "current.json.tmp"
    final = dest / "current.json"
    tmp.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(tmp, final)


def _compare_copy(src_sizes: dict[str, int], dst: Path, *, skip_rebind: bool) -> None:
    copied = _tree_sizes(dst)
    expected = dict(src_sizes)
    if skip_rebind:
        expected = {name: size for name, size in expected.items() if Path(name).name not in REBIND_FILES}
        copied = {name: size for name, size in copied.items() if Path(name).name not in REBIND_FILES}
    if set(expected) != set(copied):
        raise BootstrapError("Bản sao không khớp số file với nguồn.")
    for name, size in expected.items():
        if copied[name] != size:
            raise BootstrapError("Bản sao không khớp kích thước file với nguồn.")


def inspect_source(index_src: Path) -> tuple[dict, dict, bool]:
    manifest = _load(_find_one(index_src, "index_manifest.json"))
    state = _load(_find_one(index_src, "openie_state.json"))
    _check_identity(manifest, expected_identity())
    return manifest, state, _endpoint_mismatch(manifest, state)


def bootstrap(
    *,
    dest: Path | None = None,
    corpus_src: Path | None = None,
    index_src: Path | None = None,
    rebind: bool = False,
    embed_fn=None,
) -> Path:
    dest = Path(dest) if dest else app_dir()
    corpus_src = Path(corpus_src) if corpus_src else SOURCE_CORPUS
    index_src = Path(index_src) if index_src else SOURCE_INDEX
    dest.mkdir(parents=True, exist_ok=True)
    used = current_generation(dest)
    if used:
        raise BootstrapError(f"App đang dùng {used}. Không ghi đè.")
    if (dest / "current.json").is_file():
        raise BootstrapError("current.json đã có nhưng không hợp lệ. Không ghi đè.")
    if (dest / "index" / GEN_NAME).exists() or (dest / "corpus" / GEN_NAME).exists():
        raise BootstrapError(f"Thư mục {GEN_NAME} đã có. Không ghi đè.")
    if not corpus_src.is_dir() or not index_src.is_dir():
        raise BootstrapError("Không thấy kho hoặc chỉ mục nguồn.")

    _manifest, _state, mismatch = inspect_source(index_src)
    if mismatch and not rebind:
        raise BootstrapError(
            "Endpoint trong chỉ mục khác cấu hình hiện tại. "
            "Dừng lại. Chỉ chạy lại với --rebind-endpoint trên bản sao, sau khi được phép."
        )
    if mismatch and rebind:
        if embed_fn is None:
            raise BootstrapError("Đối chiếu vector cần hàm embedding; chưa chạy bước này.")
        verify_vectors(index_src, embed_fn)

    _require_space(dest, 2 * _source_bytes(corpus_src, index_src))

    index_parent = dest / "index"
    corpus_parent = dest / "corpus"
    index_parent.mkdir(parents=True, exist_ok=True)
    corpus_parent.mkdir(parents=True, exist_ok=True)
    index_partial = index_parent / f"{GEN_NAME}.partial"
    corpus_partial = corpus_parent / f"{GEN_NAME}.partial"
    index_final = index_parent / GEN_NAME
    corpus_final = corpus_parent / GEN_NAME
    if index_partial.exists():
        _safe_remove_partial(index_partial, index_parent)
    if corpus_partial.exists():
        _safe_remove_partial(corpus_partial, corpus_parent)

    try:
        corpus_partial.mkdir(parents=True)
        for item in corpus_src.glob("*.txt"):
            shutil.copy2(item, corpus_partial / item.name)
        _copy_tree(index_src, index_partial / "v2")
        corpus_sizes = {item.name: item.stat().st_size for item in corpus_src.glob("*.txt")}
        _compare_copy(corpus_sizes, corpus_partial, skip_rebind=False)
        _compare_copy(_tree_sizes(index_src), index_partial / "v2", skip_rebind=mismatch and rebind)
        if mismatch and rebind:
            before_m, after_m, before_s, after_s = _rewrite_endpoints(index_partial / "v2")
            _assert_only_endpoints_changed(before_m, after_m, before_s, after_s)
        os.replace(corpus_partial, corpus_final)
        os.replace(index_partial, index_final)
    except Exception:
        if index_partial.exists():
            _safe_remove_partial(index_partial, index_parent)
        if corpus_partial.exists():
            _safe_remove_partial(corpus_partial, corpus_parent)
        raise
    _write_current(dest)
    return dest / "current.json"


def azure_embed_fn(texts: list[str]):
    from openai import AzureOpenAI

    endpoint = os.getenv("AZURE_OPENAI_EMBEDDING_ENDPOINT") or os.environ["AZURE_OPENAI_ENDPOINT"]
    version = os.getenv("AZURE_OPENAI_EMBEDDING_API_VERSION") or os.environ["AZURE_OPENAI_API_VERSION"]
    deployment = os.environ["AZURE_OPENAI_EMBEDDING_DEPLOYMENT"]
    client = AzureOpenAI(
        azure_endpoint=endpoint,
        api_version=version,
        api_key=os.environ["AZURE_OPENAI_API_KEY"],
        max_retries=0,
    )
    try:
        response = client.embeddings.create(model=deployment, input=list(texts), encoding_format="float")
        items = sorted(response.data, key=lambda item: item.index)
        if [item.index for item in items] != list(range(len(texts))):
            raise BootstrapError("Phản hồi embedding không hợp lệ.")
        return [item.embedding for item in items]
    finally:
        client.close()


def print_rebind_estimate(index_src: Path) -> int:
    passages = stored_passages(index_src)
    tokens = estimate_tokens([text for text, _ in passages])
    print(f"Đối chiếu {len(passages)} đoạn.")
    print(f"Token ước tính: {tokens}.")
    print("Bước này sẽ gọi Azure để embed 5 đoạn.")
    return tokens


def _force_utf8_stdio() -> None:
    for name in ("stdout", "stderr"):
        stream = getattr(sys, name)
        reconfigure = getattr(stream, "reconfigure", None)
        if not callable(reconfigure):
            continue
        encoding = (getattr(stream, "encoding", None) or "").lower().replace("-", "")
        if encoding == "utf8":
            continue
        try:
            reconfigure(encoding="utf-8", errors="backslashreplace")
        except (AttributeError, OSError, ValueError):
            pass


def main(argv: list[str] | None = None) -> int:
    _force_utf8_stdio()
    parser = argparse.ArgumentParser(description="Sao chép chỉ mục cho app chat.")
    parser.add_argument("--rebind-endpoint", action="store_true")
    parser.add_argument("--yes", action="store_true")
    args = parser.parse_args(argv)
    from vihippo import config

    config.load_env()
    missing = missing_env_names()
    if missing:
        print("Thiếu biến môi trường: " + ", ".join(missing), file=sys.stderr)
        return 1
    dest = app_dir()
    try:
        used = current_generation(dest)
        if used:
            raise BootstrapError(f"App đang dùng {used}. Không ghi đè.")
        _manifest, _state, mismatch = inspect_source(SOURCE_INDEX)
        if mismatch and not args.rebind_endpoint:
            raise BootstrapError(
                "Endpoint trong chỉ mục khác cấu hình hiện tại. "
                "Dừng lại. Chỉ chạy lại với --rebind-endpoint trên bản sao, sau khi được phép."
            )
        embed_fn = None
        if mismatch and args.rebind_endpoint:
            print_rebind_estimate(SOURCE_INDEX)
            if not args.yes:
                print("Chưa gọi Azure và chưa sao chép. Chạy lại với --rebind-endpoint --yes nếu đồng ý.")
                return 0
            if not (os.getenv("AZURE_OPENAI_API_KEY") or "").strip():
                print("Thiếu biến môi trường: AZURE_OPENAI_API_KEY", file=sys.stderr)
                return 1
            embed_fn = azure_embed_fn
        bootstrap(dest=dest, rebind=args.rebind_endpoint, embed_fn=embed_fn)
    except BootstrapError as exc:
        print(str(exc), file=sys.stderr)
        return 1
    print("Đã ghi outputs/app/current.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
