"""Đường dẫn dữ liệu app. Chỉ ghi vào outputs/app/; kho nghiên cứu chỉ đọc."""
from __future__ import annotations

import os
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
APP_DIR = ROOT / "outputs" / "app"
DEFAULT_CORPUS_DIR = ROOT / "data" / "corpus_flat"
UI_DIST = ROOT / "chat_ui" / "dist"


def app_dir() -> Path:
    override = os.getenv("VIHIPPO_APP_DIR")
    path = Path(override) if override else APP_DIR
    path.mkdir(parents=True, exist_ok=True)
    return path


def current_state(app: Path | None = None) -> dict:
    current = (app or app_dir()) / "current.json"
    if not current.is_file():
        return {}
    import json

    try:
        return json.loads(current.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return {}


def current_generation() -> str | None:
    return current_state().get("generation")


def corpus_dir() -> Path:
    current = app_dir() / "current.json"
    if current.is_file():
        import json

        data = json.loads(current.read_text(encoding="utf-8"))
        rel = data.get("corpus")
        if rel:
            path = Path(rel)
            if not path.is_absolute():
                path = app_dir() / path
            if path.is_dir():
                return path
    override = os.getenv("VIHIPPO_CHAT_CORPUS_DIR")
    if override:
        return Path(override)
    return DEFAULT_CORPUS_DIR


def reference_date() -> str:
    """Ngày tham chiếu hiệu lực: hôm nay, ghi đè bằng VIHIPPO_REFERENCE_DATE."""
    return os.getenv("VIHIPPO_REFERENCE_DATE") or date.today().isoformat()


def fake_enabled() -> bool:
    return os.getenv("VIHIPPO_CHAT_FAKE", "").strip() in {"1", "true", "yes", "on"}


def index_dir() -> Path | None:
    current = app_dir() / "current.json"
    if not current.is_file():
        return None
    import json

    data = json.loads(current.read_text(encoding="utf-8"))
    rel = data.get("index")
    if not rel:
        return None
    path = Path(rel)
    if not path.is_absolute():
        path = app_dir() / path
    return path if path.is_dir() else None
