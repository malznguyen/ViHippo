"""SQLite cho hội thoại, tin nhắn, tệp tải lên và job lập chỉ mục."""
from __future__ import annotations

import json
import sqlite3
import threading
import uuid
from datetime import datetime, timezone
from pathlib import Path


def _now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def _new_id() -> str:
    return uuid.uuid4().hex


class Store:
    def __init__(self, path: Path):
        path.parent.mkdir(parents=True, exist_ok=True)
        self.path = path
        self._lock = threading.Lock()
        self._db = sqlite3.connect(path, timeout=30, check_same_thread=False)
        self._db.row_factory = sqlite3.Row
        self._db.execute("PRAGMA foreign_keys = ON")
        self._init()

    def _init(self) -> None:
        with self._lock:
            self._db.executescript(
                """
                CREATE TABLE IF NOT EXISTS conversations (
                    id TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS messages (
                    id TEXT PRIMARY KEY,
                    conversation_id TEXT NOT NULL,
                    role TEXT NOT NULL,
                    content TEXT NOT NULL,
                    payload TEXT,
                    created_at TEXT NOT NULL,
                    FOREIGN KEY (conversation_id) REFERENCES conversations(id) ON DELETE CASCADE
                );
                CREATE TABLE IF NOT EXISTS uploads (
                    id TEXT PRIMARY KEY,
                    original_name TEXT NOT NULL,
                    stored_name TEXT NOT NULL,
                    status TEXT NOT NULL,
                    preview TEXT,
                    created_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS jobs (
                    id TEXT PRIMARY KEY,
                    upload_id TEXT,
                    status TEXT NOT NULL,
                    progress TEXT,
                    error TEXT,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_messages_conv ON messages(conversation_id, created_at);
                """
            )
            self._db.execute("PRAGMA journal_mode=WAL")
            self._ensure_column("jobs", "pid", "INTEGER")
            self._ensure_column("jobs", "pid_created", "INTEGER")
            self._ensure_column("jobs", "generation", "TEXT")
            self._ensure_column("jobs", "approved_usd", "REAL")
            self._ensure_column("jobs", "revised_usd", "REAL")
            self._ensure_column("jobs", "kind", "TEXT")
            self._db.execute("UPDATE jobs SET kind='index' WHERE kind IS NULL OR kind=''")
            self._db.execute(
                "CREATE UNIQUE INDEX IF NOT EXISTS idx_jobs_one_running ON jobs(status) WHERE status = 'running'"
            )
            self._db.commit()

    def _ensure_column(self, table: str, name: str, ddl: str) -> None:
        rows = self._db.execute(f"PRAGMA table_info({table})").fetchall()
        if name not in {row[1] for row in rows}:
            self._db.execute(f"ALTER TABLE {table} ADD COLUMN {name} {ddl}")

    def close(self) -> None:
        with self._lock:
            self._db.close()

    def list_conversations(self) -> list[dict]:
        with self._lock:
            rows = self._db.execute(
                "SELECT id, title, created_at, updated_at FROM conversations ORDER BY updated_at DESC"
            ).fetchall()
        return [dict(row) for row in rows]

    def create_conversation(self, title: str = "Cuộc trò chuyện mới") -> dict:
        item = {"id": _new_id(), "title": title, "created_at": _now(), "updated_at": _now()}
        with self._lock:
            self._db.execute(
                "INSERT INTO conversations (id, title, created_at, updated_at) VALUES (?, ?, ?, ?)",
                (item["id"], item["title"], item["created_at"], item["updated_at"]),
            )
            self._db.commit()
        return item

    def get_conversation(self, conv_id: str) -> dict | None:
        with self._lock:
            row = self._db.execute(
                "SELECT id, title, created_at, updated_at FROM conversations WHERE id=?", (conv_id,)
            ).fetchone()
            if row is None:
                return None
            messages = self._db.execute(
                "SELECT id, role, content, payload, created_at FROM messages WHERE conversation_id=? ORDER BY created_at, rowid",
                (conv_id,),
            ).fetchall()
        item = dict(row)
        item["messages"] = [self._message_dict(m) for m in messages]
        return item

    def rename_conversation(self, conv_id: str, title: str) -> dict | None:
        title = title.strip() or "Cuộc trò chuyện mới"
        with self._lock:
            cur = self._db.execute(
                "UPDATE conversations SET title=?, updated_at=? WHERE id=?",
                (title, _now(), conv_id),
            )
            self._db.commit()
            if cur.rowcount == 0:
                return None
        return self.get_conversation(conv_id)

    def delete_conversation(self, conv_id: str) -> bool:
        with self._lock:
            cur = self._db.execute("DELETE FROM conversations WHERE id=?", (conv_id,))
            self._db.commit()
            return cur.rowcount > 0

    def add_user_message(self, conv_id: str, content: str) -> dict:
        msg = {
            "id": _new_id(),
            "role": "user",
            "content": content,
            "created_at": _now(),
        }
        with self._lock:
            self._db.execute(
                "INSERT INTO messages (id, conversation_id, role, content, payload, created_at) VALUES (?, ?, ?, ?, ?, ?)",
                (msg["id"], conv_id, "user", content, None, msg["created_at"]),
            )
            title_row = self._db.execute("SELECT title FROM conversations WHERE id=?", (conv_id,)).fetchone()
            if title_row and title_row["title"] == "Cuộc trò chuyện mới":
                title = content.strip().replace("\n", " ")
                if len(title) > 60:
                    title = title[:57] + "..."
                self._db.execute(
                    "UPDATE conversations SET title=?, updated_at=? WHERE id=?",
                    (title or "Cuộc trò chuyện mới", msg["created_at"], conv_id),
                )
            else:
                self._db.execute("UPDATE conversations SET updated_at=? WHERE id=?", (msg["created_at"], conv_id))
            self._db.commit()
        return msg

    def add_assistant_message(self, conv_id: str, payload: dict) -> dict:
        msg_id = payload.get("id") or _new_id()
        created = payload.get("created_at") or _now()
        stored = {**payload, "id": msg_id, "role": "assistant", "created_at": created}
        with self._lock:
            self._db.execute(
                "INSERT INTO messages (id, conversation_id, role, content, payload, created_at) VALUES (?, ?, ?, ?, ?, ?)",
                (msg_id, conv_id, "assistant", stored.get("content") or "", json.dumps(stored, ensure_ascii=False), created),
            )
            self._db.execute("UPDATE conversations SET updated_at=? WHERE id=?", (created, conv_id))
            self._db.commit()
        return stored

    def conversation_exists(self, conv_id: str) -> bool:
        with self._lock:
            row = self._db.execute("SELECT 1 FROM conversations WHERE id=?", (conv_id,)).fetchone()
        return row is not None

    def history_pairs(self, conv_id: str, limit: int = 3) -> list[tuple[str, str]]:
        conv = self.get_conversation(conv_id)
        if not conv:
            return []
        pairs: list[tuple[str, str]] = []
        pending_user = None
        for msg in conv["messages"]:
            if msg["role"] == "user":
                pending_user = msg["content"]
            elif msg["role"] == "assistant" and pending_user is not None:
                pairs.append((pending_user, msg["content"]))
                pending_user = None
        return pairs[-limit:]

    def create_upload(self, original_name: str, stored_name: str, status: str, preview: dict | None) -> dict:
        item = {
            "id": _new_id(),
            "original_name": original_name,
            "stored_name": stored_name,
            "status": status,
            "preview": preview,
            "created_at": _now(),
        }
        with self._lock:
            self._db.execute(
                "INSERT INTO uploads (id, original_name, stored_name, status, preview, created_at) VALUES (?, ?, ?, ?, ?, ?)",
                (item["id"], original_name, stored_name, status, json.dumps(preview, ensure_ascii=False) if preview else None, item["created_at"]),
            )
            self._db.commit()
        return item

    def list_uploads(self) -> list[dict]:
        with self._lock:
            rows = self._db.execute("SELECT * FROM uploads ORDER BY created_at DESC").fetchall()
        return [self._upload_dict(row) for row in rows]

    def get_upload(self, upload_id: str) -> dict | None:
        with self._lock:
            row = self._db.execute("SELECT * FROM uploads WHERE id=?", (upload_id,)).fetchone()
        return self._upload_dict(row) if row else None

    def update_upload(
        self,
        upload_id: str,
        *,
        status: str | None = None,
        preview: dict | None = None,
        stored_name: str | None = None,
    ) -> None:
        with self._lock:
            current = self._db.execute(
                "SELECT status, preview, stored_name FROM uploads WHERE id=?", (upload_id,)
            ).fetchone()
            if current is None:
                return
            self._db.execute(
                "UPDATE uploads SET status=?, preview=?, stored_name=? WHERE id=?",
                (
                    status or current["status"],
                    json.dumps(preview, ensure_ascii=False) if preview is not None else current["preview"],
                    stored_name if stored_name is not None else current["stored_name"],
                    upload_id,
                ),
            )
            self._db.commit()

    def delete_upload(self, upload_id: str) -> bool:
        with self._lock:
            cur = self._db.execute("DELETE FROM uploads WHERE id=?", (upload_id,))
            self._db.commit()
            return cur.rowcount > 0

    def create_job(self, upload_id: str, generation: str, approved_usd: float, status: str = "running", kind: str = "index") -> dict:
        now = _now()
        kind = "delete" if kind == "delete" else "index"
        item = {
            "id": _new_id(),
            "upload_id": upload_id,
            "status": status,
            "progress": {"stage": "copy", "done": 0, "total": 0, "label": "sao chép"},
            "error": None,
            "created_at": now,
            "updated_at": now,
            "pid": None,
            "generation": generation,
            "approved_usd": approved_usd,
            "revised_usd": None,
            "kind": kind,
        }
        with self._lock:
            try:
                self._db.execute(
                    """INSERT INTO jobs
                       (id, upload_id, status, progress, error, created_at, updated_at, pid, generation, approved_usd, revised_usd, kind)
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                    (
                        item["id"], upload_id, status, json.dumps(item["progress"], ensure_ascii=False), None,
                        now, now, None, generation, approved_usd, None, kind,
                    ),
                )
                self._db.commit()
            except sqlite3.IntegrityError:
                self._db.rollback()
                raise
        return item

    def get_job(self, job_id: str) -> dict | None:
        with self._lock:
            row = self._db.execute("SELECT * FROM jobs WHERE id=?", (job_id,)).fetchone()
        return self._job_dict(row) if row else None

    def latest_job(self, upload_id: str | None = None) -> dict | None:
        with self._lock:
            if upload_id:
                row = self._db.execute(
                    "SELECT * FROM jobs WHERE upload_id=? ORDER BY created_at DESC, rowid DESC LIMIT 1", (upload_id,)
                ).fetchone()
            else:
                row = self._db.execute("SELECT * FROM jobs ORDER BY updated_at DESC LIMIT 1").fetchone()
        return self._job_dict(row) if row else None

    def job_generations(self, *, exclude_job_id: str = "") -> set[str]:
        with self._lock:
            rows = self._db.execute(
                "SELECT generation FROM jobs WHERE generation IS NOT NULL AND id != ?", (exclude_job_id,)
            ).fetchall()
        return {row["generation"] for row in rows}

    def unfinished_index_generations(self) -> set[str]:
        """Giữ OpenIE của job chưa chốt, kể cả khi thư mục đã mất đuôi .partial."""
        with self._lock:
            rows = self._db.execute(
                "SELECT generation FROM jobs WHERE kind='index' AND status NOT IN ('succeeded', 'cancelled')"
            ).fetchall()
        return {row["generation"] for row in rows if row["generation"]}

    def running_job(self) -> dict | None:
        with self._lock:
            row = self._db.execute(
                "SELECT * FROM jobs WHERE status='running' ORDER BY created_at LIMIT 1"
            ).fetchone()
        return self._job_dict(row) if row else None

    def update_job(self, job_id: str, **fields) -> None:
        allowed = {"status", "progress", "error", "pid", "pid_created", "generation", "approved_usd", "revised_usd"}
        sets = []
        values = []
        for key, value in fields.items():
            if key not in allowed:
                continue
            if key == "progress" and not isinstance(value, str):
                value = json.dumps(value, ensure_ascii=False)
            sets.append(f"{key}=?")
            values.append(value)
        if not sets:
            return
        sets.append("updated_at=?")
        values.append(_now())
        values.append(job_id)
        with self._lock:
            try:
                self._db.execute(f"UPDATE jobs SET {', '.join(sets)} WHERE id=?", values)
                if fields.get("status") == "succeeded":
                    # Chốt cùng giao dịch để lần khởi động sau luôn biết upload nào cần dọn.
                    self._db.execute(
                        "UPDATE uploads SET status='deleted' WHERE id="
                        "(SELECT upload_id FROM jobs WHERE id=? AND kind='delete')",
                        (job_id,),
                    )
                self._db.commit()
            except sqlite3.IntegrityError:
                self._db.rollback()
                raise

    @staticmethod
    def _upload_dict(row: sqlite3.Row) -> dict:
        preview = json.loads(row["preview"]) if row["preview"] else None
        return {
            "id": row["id"],
            "original_name": row["original_name"],
            "stored_name": row["stored_name"],
            "status": row["status"],
            "preview": preview,
            "created_at": row["created_at"],
        }

    @staticmethod
    def _job_dict(row: sqlite3.Row) -> dict:
        progress = json.loads(row["progress"]) if row["progress"] else None
        return {
            "id": row["id"],
            "upload_id": row["upload_id"],
            "status": row["status"],
            "progress": progress,
            "error": row["error"],
            "created_at": row["created_at"],
            "updated_at": row["updated_at"],
            "pid": row["pid"],
            "pid_created": row["pid_created"],
            "generation": row["generation"],
            "approved_usd": row["approved_usd"],
            "revised_usd": row["revised_usd"],
            "kind": row["kind"] or "index",
        }

    @staticmethod
    def _message_dict(row: sqlite3.Row) -> dict:
        if row["role"] == "assistant" and row["payload"]:
            data = json.loads(row["payload"])
            data.setdefault("id", row["id"])
            data.setdefault("role", "assistant")
            data.setdefault("content", row["content"])
            data.setdefault("created_at", row["created_at"])
            return data
        return {
            "id": row["id"],
            "role": row["role"],
            "content": row["content"],
            "created_at": row["created_at"],
        }
