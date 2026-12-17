import json
import os
import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path


def free_data_directory() -> Path:
    root = os.environ.get("LOCALAPPDATA")
    if not root:
        raise OSError("LOCALAPPDATA is not available; Zirak AI Free requires a Windows profile.")
    return Path(root) / "Zirak AI Free"


class FreeChatStore:
    def __init__(self, path: str | Path | None = None) -> None:
        self.path = Path(path) if path else free_data_directory() / "chats.sqlite3"
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS chats (
                    id TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    messages_json TEXT NOT NULL
                )
                """
            )

    @staticmethod
    def new_chat_id() -> str:
        return str(uuid.uuid4())

    def save(self, chat_id: str, title: str, messages: list[dict[str, str]]) -> None:
        if len(messages) > 2000 or any(
            not isinstance(item, dict)
            or item.get("role") not in {"user", "assistant"}
            or not isinstance(item.get("content"), str)
            or len(item["content"]) > 100_000
            for item in messages
        ):
            raise ValueError("Conversation content is invalid or too large.")
        serialized = json.dumps(messages, ensure_ascii=False)
        if len(serialized.encode("utf-8")) > 2_000_000:
            raise ValueError("Conversation exceeds the 2 MB history limit.")
        updated_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
        with self._connect() as connection:
            connection.execute(
                """
                INSERT INTO chats (id, title, updated_at, messages_json)
                VALUES (?, ?, ?, ?)
                ON CONFLICT(id) DO UPDATE SET
                    title = excluded.title,
                    updated_at = excluded.updated_at,
                    messages_json = excluded.messages_json
                """,
                (chat_id, title[:120], updated_at, serialized),
            )

    def list_chats(self, title_filter: str = "") -> list[tuple[str, str]]:
        with self._connect() as connection:
            chats = connection.execute(
                "SELECT id, title FROM chats ORDER BY updated_at DESC LIMIT 200"
            ).fetchall()
        if not title_filter.strip():
            return chats
        query = title_filter.strip().casefold()
        return [(chat_id, title) for chat_id, title in chats if query in title.casefold()]

    def rename_chat(self, chat_id: str, title: str) -> None:
        title = title.strip()
        if not title or len(title) > 120:
            raise ValueError("Conversation titles must contain 1 to 120 characters.")
        with self._connect() as connection:
            result = connection.execute(
                "UPDATE chats SET title = ? WHERE id = ?", (title, chat_id)
            )
        if result.rowcount == 0:
            raise LookupError("Conversation was not found.")

    def delete_chat(self, chat_id: str) -> bool:
        with self._connect() as connection:
            result = connection.execute("DELETE FROM chats WHERE id = ?", (chat_id,))
        return result.rowcount > 0

    def clear_history(self) -> int:
        with self._connect() as connection:
            result = connection.execute("DELETE FROM chats")
        return result.rowcount

    def load(self, chat_id: str) -> dict[str, object] | None:
        with self._connect() as connection:
            row = connection.execute(
                "SELECT title, messages_json FROM chats WHERE id = ?", (chat_id,)
            ).fetchone()
        if row is None:
            return None
        return {"title": row[0], "messages": json.loads(row[1])}

    def _connect(self):
        return sqlite3.connect(self.path, timeout=5)
