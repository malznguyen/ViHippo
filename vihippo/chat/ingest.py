"""Xem trước tệp tải lên. Chỉ đọc cục bộ, không gọi mạng."""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

from vihippo.corpus import load_corpus, parse_document

from .library import passage_label
from .paths import corpus_dir, current_generation, reference_date
from .schools import school_of

MAX_BYTES = 20 * 1024 * 1024
MAX_DOCX_UNCOMPRESSED = 200 * 1024 * 1024
CONVERT_TIMEOUT = 60
MAX_JOB_USD = 3.0

# ước tính theo đơn giá dùng trong repo: 1 USD và 6 USD cho mỗi triệu token.
# Mỗi đoạn mới khoảng 1.430 token vào và 740 token ra, lấy từ outputs/index-real-v2.log.
INPUT_USD_PER_TOKEN = 1 / 1_000_000
OUTPUT_USD_PER_TOKEN = 6 / 1_000_000
PASSAGE_INPUT_TOKENS = 1430
PASSAGE_OUTPUT_TOKENS = 740
PASSAGE_USD = PASSAGE_INPUT_TOKENS * INPUT_USD_PER_TOKEN + PASSAGE_OUTPUT_TOKENS * OUTPUT_USD_PER_TOKEN

REFUSALS = {
    "bad_type": (
        "Chỉ nhận tệp PDF hoặc DOCX.",
        "Hãy chọn đúng định dạng rồi tải lên lại.",
    ),
    "bad_signature": (
        "Tệp không đúng chữ ký PDF hoặc DOCX.",
        "Hãy xuất lại từ Word rồi tải lên.",
    ),
    "too_large": (
        "Tệp lớn hơn 20 MB.",
        "Hãy tách văn bản rồi tải phần cần hỏi.",
    ),
    "zip_too_large": (
        "DOCX giải nén vượt 200 MB.",
        "Hãy lưu lại tệp nhỏ hơn rồi tải lên.",
    ),
    "no_text": (
        "PDF không có lớp chữ nên app chưa hỗ trợ OCR.",
        "Hãy xuất lại dạng DOCX hoặc PDF có chữ chọn được.",
    ),
    "no_passages": (
        "Không tách được đoạn nào.",
        "Hãy kiểm tra văn bản có đúng thể thức hành chính, với Điều hoặc Khoản.",
    ),
    "same_content": (
        "Không có đoạn mới so với kho hiện tại.",
        "Hãy tải văn bản có nội dung chưa có trong kho.",
    ),
    "duplicate": (
        "Số hiệu này đã có trong kho.",
        "Mở văn bản đang có để xem, đừng tải lên bản trùng.",
    ),
    "pid_changed": (
        "Tải lên làm đổi đoạn đã có trong kho nên bị từ chối.",
        "Hãy kiểm tra số hiệu có trùng văn bản cũ.",
    ),
    "too_long": (
        "Có đoạn vượt giới hạn 8191 token embedding.",
        "Hãy tách văn bản ngắn hơn rồi tải lên lại.",
    ),
    "too_expensive": (
        "Ước tính vượt 3 USD.",
        "Hãy tách thành văn bản nhỏ hơn.",
    ),
    "timeout": (
        "Đọc tệp quá 60 giây.",
        "Hãy thử tệp nhỏ hơn.",
    ),
    "convert_failed": (
        "Không đọc được tệp.",
        "Hãy xuất lại PDF hoặc DOCX rồi thử lại.",
    ),
}


def format_usd(amount: float) -> str:
    digits = 2 if amount >= 0.01 else 4
    text = f"{amount:.{digits}f}".replace(".", ",")
    return f"khoảng {text} USD"


def passage_cost(count: int) -> float:
    return count * PASSAGE_USD


def refusal(code: str, **extra) -> dict:
    message, nxt = REFUSALS[code]
    payload = {"code": code, "message": message, "next": nxt}
    payload.update(extra)
    return payload


def suffix_of(name: str) -> str:
    lower = (name or "").lower()
    if lower.endswith(".pdf"):
        return ".pdf"
    if lower.endswith(".docx"):
        return ".docx"
    return ""


def check_bytes(name: str, data: bytes) -> dict | None:
    suffix = suffix_of(name)
    if suffix not in {".pdf", ".docx"}:
        return refusal("bad_type")
    if len(data) > MAX_BYTES:
        return refusal("too_large")
    if suffix == ".pdf":
        if not data.startswith(b"%PDF"):
            return refusal("bad_signature")
        return None
    if not data.startswith(b"PK\x03\x04"):
        return refusal("bad_signature")
    try:
        total = _docx_uncompressed(data)
    except zipfile.BadZipFile:
        return refusal("bad_signature")
    if total > MAX_DOCX_UNCOMPRESSED:
        return refusal("zip_too_large")
    return None


def _docx_uncompressed(data: bytes) -> int:
    import io

    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        names = set(archive.namelist())
        if "word/document.xml" not in names:
            raise zipfile.BadZipFile
        return sum(info.file_size for info in archive.infolist())


def convert_file(path: Path) -> dict:
    """Chạy convert_parts ở tiến trình con. Quá 60 giây thì hủy."""
    with tempfile.TemporaryDirectory() as tmp:
        dest = Path(tmp) / "parts.json"
        from .paths import ROOT

        proc = subprocess.Popen(
            [sys.executable, "-m", "vihippo.chat.convert_worker", str(path), str(dest)],
            cwd=str(ROOT),
        )
        try:
            proc.wait(timeout=CONVERT_TIMEOUT)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait(timeout=10)
            return {"ok": False, "code": "timeout"}
        if not dest.is_file():
            return {"ok": False, "code": "convert_failed"}
        try:
            return json.loads(dest.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            return {"ok": False, "code": "convert_failed"}


def build_preview(upload_id: str, part_dir: Path) -> dict:
    """Nạp thử kho hiện tại cộng văn bản mới. part_dir đã có các file upload-<id>__nn.txt."""
    from vihippo.retrievers.dense import validate_lengths

    current = corpus_dir()
    old = load_corpus(current, reference_date=reference_date())
    work = Path(tempfile.mkdtemp(prefix="preview-"))
    try:
        for item in current.glob("*.txt"):
            shutil.copy2(item, work / item.name)
        for item in part_dir.glob("*.txt"):
            shutil.copy2(item, work / item.name)
        new_docs = []
        for path in sorted(part_dir.glob("*.txt")):
            doc, passages, _can_cu = parse_document(path)
            new_docs.append((doc, passages))
        if not new_docs or all(not passages for _doc, passages in new_docs):
            return _refused("no_passages", 0)
        duplicate = _content_duplicate(old, new_docs)
        if duplicate is not None:
            return _refused("duplicate", 0, duplicate=duplicate)
        try:
            merged = load_corpus(work, reference_date=reference_date())
        except ValueError:
            return _refused("pid_changed", 0)
        pid_problem = _old_passages_changed(old, merged)
        if pid_problem:
            return _refused("pid_changed", 0)
        old_contents = {item.content for item in old.passages.values()}
        new_passages = [
            passage for passage in merged.passages.values()
            if passage.content not in old_contents and _is_upload_passage(merged, passage, upload_id)
        ]
        try:
            validate_lengths([passage.content for passage in new_passages])
        except ValueError:
            return _refused("too_long", len(new_passages))
        if not new_passages:
            return _refused("same_content", 0)
        estimate = passage_cost(len(new_passages))
        documents = _document_views(merged, upload_id)
        changes = _status_changes(old, merged)
        warnings = _warnings(part_dir, documents, old, upload_id)
        refused = refusal("too_expensive") if estimate > MAX_JOB_USD else None
        return {
            "documents": documents,
            "relations": _relations(merged, upload_id),
            "warnings": warnings,
            "status_changes": changes,
            "new_passages": len(new_passages),
            "estimate_usd": estimate,
            "estimate_label": format_usd(estimate),
            "can_index": refused is None and len(new_passages) > 0,
            "refusal": refused,
            "duplicate": None,
            "generation": current_generation(),
        }
    finally:
        shutil.rmtree(work, ignore_errors=True)


def write_parts(upload_id: str, parts: list[dict], dest: Path) -> list[Path]:
    dest.mkdir(parents=True, exist_ok=True)
    written = []
    for index, part in enumerate(parts, start=1):
        text = (part.get("text") or "").strip()
        if not text:
            continue
        path = dest / f"upload-{upload_id}__{index:02d}.txt"
        path.write_text(text + "\n", encoding="utf-8")
        written.append(path)
    return written


def _refused(code: str, count: int, **extra) -> dict:
    return {
        "documents": [],
        "relations": [],
        "warnings": [],
        "status_changes": [],
        "new_passages": count,
        "estimate_usd": passage_cost(count),
        "estimate_label": format_usd(passage_cost(count)),
        "can_index": False,
        "refusal": refusal(code),
        "duplicate": extra.get("duplicate"),
        "generation": current_generation(),
    }


def _content_duplicate(old, new_docs) -> dict | None:
    by_id = {doc.doc_id: doc for doc in old.docs.values() if not doc.external}
    by_so: dict[str, list] = {}
    for doc in old.docs.values():
        if doc.external or not doc.so or not doc.passages:
            continue
        by_so.setdefault(doc.so, []).append(doc)
    for doc, passages in new_docs:
        if not passages:
            continue
        existing = by_id.get(doc.doc_id)
        if existing is None and doc.so:
            matches = by_so.get(doc.so) or []
            existing = matches[0] if matches else None
        if existing is not None:
            return {"doc_id": existing.doc_id, "short": existing.short, "so": existing.so}
    return None


def _old_passages_changed(old, merged) -> bool:
    for pid, passage in old.passages.items():
        updated = merged.passages.get(pid)
        if updated is None or updated.content != passage.content:
            return True
    return False


def _is_upload_passage(corpus, passage, upload_id: str) -> bool:
    doc = corpus.docs.get(passage.doc_id)
    return bool(doc and doc.file and doc.file.startswith(f"upload-{upload_id}__"))


def _document_views(corpus, upload_id: str) -> list[dict]:
    views = []
    for doc in corpus.docs.values():
        if not doc.file or not doc.file.startswith(f"upload-{upload_id}__"):
            continue
        views.append({
            "id": doc.doc_id,
            "loai": doc.loai,
            "school": school_of(doc.raw),
            "so": doc.so,
            "short": doc.short,
            "trich_yeu": doc.trich_yeu,
            "ngay_ban_hanh": doc.ngay_ban_hanh,
            "hieu_luc": doc.hieu_luc,
            "status": doc.status,
            "passages": [
                {
                    "pid": corpus.passages[pid].pid,
                    "label": passage_label(corpus.passages[pid]),
                    "text": corpus.passages[pid].text,
                    "status": corpus.passages[pid].status,
                }
                for pid in doc.passages
            ],
        })
    return views


def delete_preview(upload_id: str) -> dict:
    """Đọc kho hiện tại và kho sau khi bỏ lần tải lên. Không sửa chỉ mục."""
    current = corpus_dir()
    old = load_corpus(current, reference_date=reference_date())
    prefix = f"upload-{upload_id}__"
    documents = []
    passages = 0
    for doc in old.docs.values():
        if doc.external or not doc.file or not doc.file.startswith(prefix):
            continue
        documents.append({
            "id": doc.doc_id,
            "so": doc.so,
            "short": doc.short,
            "trich_yeu": doc.trich_yeu,
        })
        passages += len(doc.passages)
    work = Path(tempfile.mkdtemp(prefix="delete-preview-"))
    try:
        for item in current.glob("*.txt"):
            if item.name.startswith(prefix):
                continue
            shutil.copy2(item, work / item.name)
        kept = load_corpus(work, reference_date=reference_date())
    finally:
        shutil.rmtree(work, ignore_errors=True)
    changes = []
    for pid, passage in old.passages.items():
        updated = kept.passages.get(pid)
        if updated is None or updated.status == passage.status:
            continue
        changes.append({
            "pid": pid,
            "doc_id": passage.doc_id,
            "label": passage_label(updated),
            "before": passage.status,
            "after": updated.status,
            "note": updated.status_note,
            "short": kept.docs[updated.doc_id].short if updated.doc_id in kept.docs else passage.doc_id,
        })
    return {
        "upload_id": upload_id,
        "documents": documents,
        "passages": passages,
        "status_changes": changes,
    }


def _status_changes(old, merged) -> list[dict]:
    changes = []
    for pid, passage in old.passages.items():
        updated = merged.passages[pid]
        if updated.status == passage.status:
            continue
        changes.append({
            "pid": pid,
            "doc_id": passage.doc_id,
            "label": passage_label(updated),
            "before": passage.status,
            "after": updated.status,
            "note": updated.status_note,
        })
    return changes


def _warnings(part_dir: Path, documents: list[dict], old, upload_id: str) -> list[str]:
    warnings = []
    if any(path.stat().st_size for path in part_dir.glob("*.appendix")):
        warnings.append("Phụ lục không được lập chỉ mục.")
    for doc in documents:
        if not doc.get("so"):
            warnings.append("Văn bản chưa có số hiệu.")
        if not doc.get("ngay_ban_hanh"):
            warnings.append("Văn bản chưa có ngày ban hành.")
        so = doc.get("so")
        if so and any(item.external and item.so == so for item in old.docs.values()):
            warnings.append(f"Số {so} trước đây chỉ được trích dẫn. Tải bản đầy đủ sẽ gắn nội dung cho số này.")
    del upload_id
    return list(dict.fromkeys(warnings))


def _relations(corpus, upload_id: str) -> list[dict]:
    ids = {
        doc.doc_id for doc in corpus.docs.values()
        if doc.file and doc.file.startswith(f"upload-{upload_id}__")
    }
    found = []
    for rel in corpus.relations:
        if rel.src_doc not in ids and rel.dst_doc not in ids:
            continue
        found.append({
            "kind": rel.kind,
            "src_doc": rel.src_doc,
            "dst_doc": rel.dst_doc,
            "evidence": rel.evidence,
        })
    return found


def note_appendix(part_dir: Path, upload_id: str, parts: list[dict]) -> None:
    for index, part in enumerate(parts, start=1):
        appendix = part.get("appendix")
        if appendix:
            (part_dir / f"upload-{upload_id}__{index:02d}.appendix").write_text(appendix, encoding="utf-8")
