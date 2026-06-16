import sqlite3
import uuid
from collections.abc import Sequence
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

DB_PATH = Path("/data/localtalk.db")


def _get_conn() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


def init_db() -> None:
    conn = _get_conn()
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS conversations (
            id TEXT PRIMARY KEY,
            title TEXT NOT NULL,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            conversation_id TEXT NOT NULL,
            role TEXT NOT NULL,
            content TEXT NOT NULL DEFAULT '',
            audio_url TEXT,
            audio_token TEXT,
            audio_pending INTEGER DEFAULT 0,
            created_at TEXT NOT NULL,
            FOREIGN KEY (conversation_id) REFERENCES conversations(id) ON DELETE CASCADE
        );
        CREATE TABLE IF NOT EXISTS message_files (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            message_id INTEGER NOT NULL,
            filename TEXT NOT NULL,
            content TEXT NOT NULL DEFAULT '',
            content_type TEXT NOT NULL DEFAULT '',
            mode TEXT NOT NULL DEFAULT 'context',
            audio_url TEXT,
            audio_token TEXT,
            audio_pending INTEGER DEFAULT 0,
            FOREIGN KEY (message_id) REFERENCES messages(id) ON DELETE CASCADE
        );
    """)
    conn.commit()
    conn.close()


def create_conversation(title: str = "New conversation") -> dict[str, Any]:
    conn = _get_conn()
    cid = str(uuid.uuid4())
    now = datetime.now(timezone.utc).isoformat()
    conn.execute(
        "INSERT INTO conversations (id, title, created_at, updated_at) VALUES (?, ?, ?, ?)",
        (cid, title, now, now),
    )
    conn.commit()
    row = conn.execute("SELECT * FROM conversations WHERE id = ?", (cid,)).fetchone()
    conn.close()
    return dict(row)


def ensure_conversation(cid: str, title: str = "New conversation") -> dict[str, Any]:
    conn = _get_conn()
    existing = conn.execute("SELECT * FROM conversations WHERE id = ?", (cid,)).fetchone()
    if existing:
        conn.close()
        return dict(existing)
    now = datetime.now(timezone.utc).isoformat()
    conn.execute(
        "INSERT INTO conversations (id, title, created_at, updated_at) VALUES (?, ?, ?, ?)",
        (cid, title, now, now),
    )
    conn.commit()
    row = conn.execute("SELECT * FROM conversations WHERE id = ?", (cid,)).fetchone()
    conn.close()
    return dict(row)


def list_conversations() -> list[dict[str, Any]]:
    conn = _get_conn()
    rows = conn.execute(
        """SELECT id, title, created_at, updated_at,
                  (SELECT COUNT(*) FROM messages WHERE conversation_id = c.id) as message_count
           FROM conversations c ORDER BY updated_at DESC"""
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_conversation(cid: str) -> dict[str, Any] | None:
    conn = _get_conn()
    conv = conn.execute("SELECT * FROM conversations WHERE id = ?", (cid,)).fetchone()
    if not conv:
        conn.close()
        return None
    result = dict(conv)
    msgs = conn.execute(
        "SELECT * FROM messages WHERE conversation_id = ? ORDER BY id", (cid,)
    ).fetchall()
    result["messages"] = []
    for m in msgs:
        msg = dict(m)
        msg["files"] = [
            dict(f)
            for f in conn.execute(
                "SELECT * FROM message_files WHERE message_id = ?", (m["id"],)
            ).fetchall()
        ]
        result["messages"].append(msg)
    conn.close()
    return result


def save_message(
    conversation_id: str,
    role: str,
    content: str,
    audio_url: str | None = None,
    audio_token: str | None = None,
    audio_pending: bool = False,
    files: Sequence[dict[str, Any]] | None = None,
) -> int:
    conn = _get_conn()
    now = datetime.now(timezone.utc).isoformat()
    cur = conn.execute(
        """INSERT INTO messages
           (conversation_id, role, content, audio_url, audio_token, audio_pending, created_at)
           VALUES (?, ?, ?, ?, ?, ?, ?)""",
        (conversation_id, role, content, audio_url, audio_token, int(audio_pending), now),
    )
    mid = cur.lastrowid
    if files:
        for f in files:
            conn.execute(
                """INSERT INTO message_files
                   (message_id, filename, content, content_type, mode, audio_url, audio_token, audio_pending)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    mid,
                    f.get("filename", ""),
                    f.get("content", ""),
                    f.get("content_type", ""),
                    f.get("mode", "context"),
                    f.get("audioUrl"),
                    f.get("audioToken"),
                    int(f.get("audioPending", False)),
                ),
            )
    conn.execute(
        "UPDATE conversations SET updated_at = ? WHERE id = ?",
        (now, conversation_id),
    )
    conn.commit()
    conn.close()
    return mid


def update_message_audio(
    message_id: int,
    audio_url: str,
) -> None:
    conn = _get_conn()
    conn.execute(
        "UPDATE messages SET audio_url = ?, audio_token = NULL, audio_pending = 0 WHERE id = ?",
        (audio_url, message_id),
    )
    conn.commit()
    conn.close()


def update_message_content(
    message_id: int,
    content: str,
) -> None:
    conn = _get_conn()
    conn.execute(
        "UPDATE messages SET content = ? WHERE id = ?",
        (content, message_id),
    )
    conn.commit()
    conn.close()


def update_file_audio(
    message_id: int,
    filename: str,
    audio_url: str,
) -> None:
    conn = _get_conn()
    conn.execute(
        """UPDATE message_files
           SET audio_url = ?, audio_token = NULL, audio_pending = 0
           WHERE message_id = ? AND filename = ?""",
        (audio_url, message_id, filename),
    )
    conn.commit()
    conn.close()


def delete_conversation(cid: str) -> None:
    conn = _get_conn()
    conn.execute("DELETE FROM conversations WHERE id = ?", (cid,))
    conn.commit()
    conn.close()


def update_conversation_title(cid: str, title: str) -> None:
    conn = _get_conn()
    conn.execute(
        "UPDATE conversations SET title = ?, updated_at = ? WHERE id = ?",
        (title, datetime.now(timezone.utc).isoformat(), cid),
    )
    conn.commit()
    conn.close()
