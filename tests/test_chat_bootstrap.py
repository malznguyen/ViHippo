import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest

from vihippo.chat import bootstrap as boot
from vihippo.chat.bootstrap import BootstrapError, bootstrap, main

OLD_EMBED = "https://old-embed.example"
OLD_CHAT = "https://old-chat.example"
NEW_EMBED = "https://new-embed.example"
NEW_CHAT = "https://new-chat.example"
SECRET = "super-secret-value-xyz"


def _hash_tree(root: Path) -> dict[str, str]:
    out = {}
    for path in sorted(root.rglob("*")):
        if path.is_file():
            out[str(path.relative_to(root))] = hashlib.sha256(path.read_bytes()).hexdigest()
    return out


def _vec(index: int) -> list[float]:
    vec = np.zeros(8, dtype=np.float32)
    vec[index % 8] = 1
    return vec.tolist()


def _write_fixture(root: Path, rows: int = 9) -> tuple[Path, Path]:
    corpus = root / "corpus_src"
    index = root / "index_src"
    corpus.mkdir()
    (corpus / "mau.txt").write_text("Điều 1. Nội dung mẫu.\n", encoding="utf-8")
    leaf = index / "idempotent-v1" / "corpus-v2" / "azure-demo" / "chat_embed"
    leaf.mkdir(parents=True)
    (index / "skip.lock").write_text("lock", encoding="utf-8")
    (leaf / "note.lock").write_text("lock", encoding="utf-8")
    manifest = {
        "schema_version": 1,
        "rag_type": "hippo",
        "unknown_top": "giữ nguyên",
        "embedding": {
            "provider": "openai",
            "azure_endpoint": OLD_EMBED,
            "azure_api_version": "2024-10-21",
            "azure_deployment": "text-embedding-3-large",
            "note": "không đổi",
        },
        "openie": {
            "identity": {
                "azure_endpoint": OLD_CHAT,
                "azure_api_version": "2024-10-21",
                "azure_deployment": "gpt-chat",
            },
            "producer": {"endpoint": OLD_CHAT, "mode": "azure"},
        },
    }
    state = {
        "docs": [{"id": "chunk-0", "text": "nội dung docs phải giữ"}],
        "unknown_state": {"keep": True},
        "provenance": {
            "identity": {"azure_endpoint": OLD_CHAT, "azure_deployment": "gpt-chat"},
            "producer": {"endpoint": OLD_CHAT, "mode": "azure"},
        },
    }
    (leaf / "index_manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    (leaf / "openie_state.json").write_text(json.dumps(state), encoding="utf-8")
    records = []
    for i in range(rows):
        records.append({"hash_id": f"chunk-{i}", "content": f"đoạn {i}", "embedding": _vec(i)})
    (leaf / "chunk_embeddings").mkdir()
    pd.DataFrame(records).to_parquet(leaf / "chunk_embeddings" / "vdb_chunk.parquet")
    return corpus, index


def _env(monkeypatch, embed=OLD_EMBED, chat=OLD_CHAT, deployment="text-embedding-3-large"):
    monkeypatch.setenv("AZURE_OPENAI_ENDPOINT", chat)
    monkeypatch.setenv("AZURE_OPENAI_EMBEDDING_ENDPOINT", embed)
    monkeypatch.setenv("AZURE_OPENAI_API_VERSION", "2024-10-21")
    monkeypatch.setenv("AZURE_OPENAI_DEPLOYMENT", "gpt-chat")
    monkeypatch.setenv("AZURE_OPENAI_EMBEDDING_DEPLOYMENT", deployment)
    monkeypatch.setenv("AZURE_OPENAI_API_KEY", SECRET)
    monkeypatch.setenv("VIHIPPO_EMBEDDING_PROVIDER", "azure")


def _embed_matching(texts):
    return [_vec(int(text.split()[-1])) for text in texts]


def _cli_paths(monkeypatch, corpus, index, dest):
    monkeypatch.setattr(boot, "SOURCE_CORPUS", corpus)
    monkeypatch.setattr(boot, "SOURCE_INDEX", index)
    monkeypatch.setenv("VIHIPPO_APP_DIR", str(dest))


def test_bootstrap_does_not_change_source(tmp_path, monkeypatch):
    corpus, index = _write_fixture(tmp_path)
    _env(monkeypatch)
    before = {"corpus": _hash_tree(corpus), "index": _hash_tree(index)}
    dest = tmp_path / "app"
    bootstrap(dest=dest, corpus_src=corpus, index_src=index)
    assert _hash_tree(corpus) == before["corpus"]
    assert _hash_tree(index) == before["index"]
    assert (dest / "corpus" / "gen-0001" / "mau.txt").is_file()
    assert not list((dest / "index").rglob("*.lock"))
    current = json.loads((dest / "current.json").read_text(encoding="utf-8"))
    assert current["generation"] == "gen-0001"
    assert current["corpus"] == "corpus/gen-0001"
    assert current["index"] == "index/gen-0001"


def test_cli_main_writes_utf8_when_output_redirected(tmp_path):
    dest = tmp_path / "app"
    (dest / "corpus" / "gen-0001").mkdir(parents=True)
    (dest / "index" / "gen-0001").mkdir(parents=True)
    (dest / "current.json").write_text(
        json.dumps({"generation": "gen-0001", "corpus": "corpus/gen-0001", "index": "index/gen-0001"}),
        encoding="utf-8",
    )
    env = os.environ.copy()
    env.pop("PYTHONUTF8", None)
    env.pop("PYTHONIOENCODING", None)
    env["VIHIPPO_APP_DIR"] = str(dest)
    proc = subprocess.run(
        [sys.executable, "-m", "vihippo.chat.bootstrap"],
        cwd=Path(__file__).resolve().parents[1],
        env=env,
        capture_output=True,
        check=False,
    )
    err = proc.stderr.decode("utf-8", errors="replace")
    out = proc.stdout.decode("utf-8", errors="replace")
    assert "UnicodeEncodeError" not in err
    assert "UnicodeEncodeError" not in out
    assert proc.returncode == 1
    assert "đang dùng gen-0001" in err or "Thiếu biến môi trường" in err


def test_cli_main_loads_env_before_reading_endpoints(tmp_path, monkeypatch):
    corpus, index = _write_fixture(tmp_path)
    dest = tmp_path / "app"
    for name in (
        "AZURE_OPENAI_ENDPOINT",
        "AZURE_OPENAI_EMBEDDING_ENDPOINT",
        "AZURE_OPENAI_API_VERSION",
        "AZURE_OPENAI_DEPLOYMENT",
        "AZURE_OPENAI_EMBEDDING_DEPLOYMENT",
        "AZURE_OPENAI_API_KEY",
    ):
        monkeypatch.delenv(name, raising=False)
    called = {"load": False}

    def fake_load():
        called["load"] = True
        _env(monkeypatch)

    monkeypatch.setattr("vihippo.config.load_env", fake_load)
    _cli_paths(monkeypatch, corpus, index, dest)
    assert main([]) == 0
    assert called["load"] is True
    assert (dest / "current.json").is_file()


def test_cli_missing_env_names_only(tmp_path, monkeypatch, capsys):
    corpus, index = _write_fixture(tmp_path)
    dest = tmp_path / "app"
    monkeypatch.setattr("vihippo.config.load_env", lambda: None)
    for name in boot.REQUIRED_ENV:
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("AZURE_OPENAI_API_KEY", SECRET)
    _cli_paths(monkeypatch, corpus, index, dest)
    assert main([]) == 1
    captured = capsys.readouterr()
    text = captured.out + captured.err
    assert "AZURE_OPENAI_ENDPOINT" in text
    assert SECRET not in text
    assert not (dest / "current.json").exists()


def test_cli_identity_mismatch_stops_even_when_endpoint_matches(tmp_path, monkeypatch):
    corpus, index = _write_fixture(tmp_path)
    dest = tmp_path / "app"
    _env(monkeypatch, deployment="deployment-khac")
    monkeypatch.setattr("vihippo.config.load_env", lambda: None)
    _cli_paths(monkeypatch, corpus, index, dest)
    assert main([]) == 1
    assert not (dest / "index" / "gen-0001").exists()
    assert not (dest / "current.json").exists()


def test_identity_empty_value_is_mismatch(tmp_path, monkeypatch):
    corpus, index = _write_fixture(tmp_path)
    _env(monkeypatch)
    manifest_path = next(index.rglob("index_manifest.json"))
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest["embedding"]["provider"] = ""
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
    dest = tmp_path / "app"
    with pytest.raises(BootstrapError, match="không khớp"):
        bootstrap(dest=dest, corpus_src=corpus, index_src=index)
    assert not (dest / "current.json").exists()


def test_rerun_stops_when_current_generation_exists(tmp_path, monkeypatch):
    corpus, index = _write_fixture(tmp_path)
    _env(monkeypatch)
    dest = tmp_path / "app"
    bootstrap(dest=dest, corpus_src=corpus, index_src=index)
    current = json.loads((dest / "current.json").read_text(encoding="utf-8"))
    current["generation"] = "gen-0002"
    current["corpus"] = "corpus/gen-0002"
    current["index"] = "index/gen-0002"
    (dest / "corpus" / "gen-0002").mkdir()
    (dest / "index" / "gen-0002").mkdir()
    (dest / "current.json").write_text(json.dumps(current), encoding="utf-8")
    before = _hash_tree(dest)
    with pytest.raises(BootstrapError, match="gen-0002"):
        bootstrap(dest=dest, corpus_src=corpus, index_src=index)
    assert _hash_tree(dest) == before


def test_rerun_does_not_overwrite_rebound_generation(tmp_path, monkeypatch):
    corpus, index = _write_fixture(tmp_path)
    _env(monkeypatch, embed=NEW_EMBED, chat=NEW_CHAT)
    dest = tmp_path / "app"
    bootstrap(dest=dest, corpus_src=corpus, index_src=index, rebind=True, embed_fn=_embed_matching)
    rebound = json.loads(next((dest / "index").rglob("index_manifest.json")).read_text(encoding="utf-8"))
    assert rebound["embedding"]["azure_endpoint"] == NEW_EMBED
    before = _hash_tree(dest)
    _env(monkeypatch, embed=OLD_EMBED, chat=OLD_CHAT)
    with pytest.raises(BootstrapError, match="gen-0001"):
        bootstrap(dest=dest, corpus_src=corpus, index_src=index)
    assert _hash_tree(dest) == before
    still = json.loads(next((dest / "index").rglob("index_manifest.json")).read_text(encoding="utf-8"))
    assert still["embedding"]["azure_endpoint"] == NEW_EMBED


def test_endpoint_mismatch_stops_without_copy(tmp_path, monkeypatch):
    corpus, index = _write_fixture(tmp_path)
    _env(monkeypatch, embed=NEW_EMBED, chat=NEW_CHAT)
    dest = tmp_path / "app"
    with pytest.raises(BootstrapError, match="Endpoint"):
        bootstrap(dest=dest, corpus_src=corpus, index_src=index)
    assert not (dest / "current.json").exists()
    assert not (dest / "index" / "gen-0001").exists()
    assert not (dest / "corpus" / "gen-0001").exists()


def test_rebind_updates_only_endpoint_fields(tmp_path, monkeypatch):
    corpus, index = _write_fixture(tmp_path)
    _env(monkeypatch, embed=NEW_EMBED, chat=NEW_CHAT)
    dest = tmp_path / "app"
    source_manifest = json.loads(next(index.rglob("index_manifest.json")).read_text(encoding="utf-8"))
    source_state = json.loads(next(index.rglob("openie_state.json")).read_text(encoding="utf-8"))
    bootstrap(dest=dest, corpus_src=corpus, index_src=index, rebind=True, embed_fn=_embed_matching)
    manifest = json.loads(next((dest / "index").rglob("index_manifest.json")).read_text(encoding="utf-8"))
    state = json.loads(next((dest / "index").rglob("openie_state.json")).read_text(encoding="utf-8"))
    changed = set(boot.endpoint_change_paths(source_manifest, manifest)) | set(
        boot.endpoint_change_paths(source_state, state)
    )
    assert changed == boot.ALLOWED_ENDPOINT_PATHS
    assert manifest["unknown_top"] == "giữ nguyên"
    assert manifest["embedding"]["note"] == "không đổi"
    assert state["docs"] == source_state["docs"]
    assert state["unknown_state"] == {"keep": True}
    assert source_manifest["embedding"]["azure_endpoint"] == OLD_EMBED


def test_rebind_uses_spread_passages_not_first_five(tmp_path, monkeypatch):
    corpus, index = _write_fixture(tmp_path, rows=9)
    _env(monkeypatch, embed=NEW_EMBED, chat=NEW_CHAT)
    dest = tmp_path / "app"
    seen = []

    def embed_fn(texts):
        seen.extend(texts)
        return _embed_matching(texts)

    bootstrap(dest=dest, corpus_src=corpus, index_src=index, rebind=True, embed_fn=embed_fn)
    assert seen == ["đoạn 0", "đoạn 2", "đoạn 4", "đoạn 6", "đoạn 8"]


def test_rebind_stops_when_identity_differs(tmp_path, monkeypatch):
    corpus, index = _write_fixture(tmp_path)
    _env(monkeypatch, embed=NEW_EMBED, chat=NEW_CHAT, deployment="khac")
    dest = tmp_path / "app"
    with pytest.raises(BootstrapError, match="không khớp"):
        bootstrap(dest=dest, corpus_src=corpus, index_src=index, rebind=True, embed_fn=_embed_matching)
    assert not (dest / "current.json").exists()
    assert not (dest / "index" / "gen-0001").exists()


def test_rebind_stops_when_cosine_too_low_before_copy(tmp_path, monkeypatch):
    corpus, index = _write_fixture(tmp_path)
    _env(monkeypatch, embed=NEW_EMBED, chat=NEW_CHAT)
    dest = tmp_path / "app"
    with pytest.raises(BootstrapError, match="Vector"):
        bootstrap(
            dest=dest,
            corpus_src=corpus,
            index_src=index,
            rebind=True,
            embed_fn=lambda texts: [np.array([0, 0, 0, 1, 0, 0, 0, 0], dtype=np.float32) for _ in texts],
        )
    assert not (dest / "index" / "gen-0001").exists()
    assert not (dest / "current.json").exists()


def test_cli_rebind_without_yes_prints_estimate_and_copies_nothing(tmp_path, monkeypatch, capsys):
    corpus, index = _write_fixture(tmp_path)
    dest = tmp_path / "app"
    _env(monkeypatch, embed=NEW_EMBED, chat=NEW_CHAT)
    monkeypatch.setattr("vihippo.config.load_env", lambda: None)
    _cli_paths(monkeypatch, corpus, index, dest)

    def boom(*_args, **_kwargs):
        raise AssertionError("không được gọi Azure")

    monkeypatch.setattr(boot, "azure_embed_fn", boom)
    assert main(["--rebind-endpoint"]) == 0
    text = capsys.readouterr().out
    assert "Đối chiếu 5 đoạn." in text
    assert "Token ước tính:" in text
    assert "sẽ gọi Azure" in text
    assert not (dest / "current.json").exists()
    assert not (dest / "index").exists()


def test_cli_rebind_yes_uses_azure_without_disk_cache(tmp_path, monkeypatch):
    corpus, index = _write_fixture(tmp_path)
    dest = tmp_path / "app"
    _env(monkeypatch, embed=NEW_EMBED, chat=NEW_CHAT)
    monkeypatch.setattr("vihippo.config.load_env", lambda: None)
    _cli_paths(monkeypatch, corpus, index, dest)
    calls = {"n": 0}

    def fake_embed(texts):
        calls["n"] += 1
        return _embed_matching(texts)

    monkeypatch.setattr(boot, "azure_embed_fn", fake_embed)
    assert main(["--rebind-endpoint", "--yes"]) == 0
    assert calls["n"] == 1
    manifest = json.loads(next((dest / "index").rglob("index_manifest.json")).read_text(encoding="utf-8"))
    assert manifest["embedding"]["azure_endpoint"] == NEW_EMBED
    assert not list(dest.rglob("*.npy"))


def test_not_enough_disk_stops_before_copy(tmp_path, monkeypatch):
    corpus, index = _write_fixture(tmp_path)
    _env(monkeypatch)
    dest = tmp_path / "app"
    monkeypatch.setattr(boot.shutil, "disk_usage", lambda _path: SimpleNamespace(free=1))
    with pytest.raises(BootstrapError, match="dung lượng"):
        bootstrap(dest=dest, corpus_src=corpus, index_src=index)
    assert not (dest / "index" / "gen-0001").exists()
