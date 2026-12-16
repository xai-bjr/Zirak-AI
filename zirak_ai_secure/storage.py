import hashlib
import hmac
import json
import os
import secrets
import sqlite3
import tempfile
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterator

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from .crypto import CryptoError, protect_for_current_user, unprotect_for_current_user


class SecureStoreError(RuntimeError):
    pass


def default_data_directory() -> Path:
    root = os.environ.get("LOCALAPPDATA")
    if not root:
        raise SecureStoreError("LOCALAPPDATA is not available; Secure Edition requires a Windows user profile.")
    return Path(root) / "Zirak AI Secure"


class SecureStore:
    def __init__(
        self,
        database_path: str | Path | None = None,
        key_path: str | Path | None = None,
    ) -> None:
        if database_path is None:
            data_directory = default_data_directory()
            database_path = data_directory / "secure.sqlite3"
        else:
            database_path = Path(database_path)
            data_directory = database_path.parent
        self.path = Path(database_path)
        self.key_path = Path(key_path) if key_path else data_directory / "master.key.dpapi"
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.key_path.parent.mkdir(parents=True, exist_ok=True)
        self._key = self._load_key()
        if len(self._key) != 32:
            raise SecureStoreError("The protected data key is invalid.")
        self._create_schema()
        if not self.verify_audit_chain():
            raise SecureStoreError("The security audit chain is invalid; refusing to start.")

    def _load_key(self) -> bytes:
        if self.key_path.exists():
            try:
                key = unprotect_for_current_user(self.key_path.read_bytes())
            except (OSError, CryptoError) as error:
                raise SecureStoreError("The protected data key cannot be opened.") from error
            return key
        if self.path.exists() and self.path.stat().st_size:
            raise SecureStoreError(
                "The protected data key is missing while the encrypted database exists. "
                "Refusing to create a replacement key."
            )
        key = secrets.token_bytes(32)
        protected = protect_for_current_user(key)
        handle, temporary_name = tempfile.mkstemp(
            prefix="master-key-", suffix=".tmp", dir=self.key_path.parent
        )
        selected_key = key
        try:
            with os.fdopen(handle, "wb") as stream:
                stream.write(protected)
                stream.flush()
                os.fsync(stream.fileno())
            try:
                os.link(temporary_name, self.key_path)
            except FileExistsError:
                try:
                    selected_key = unprotect_for_current_user(
                        self.key_path.read_bytes()
                    )
                except (OSError, CryptoError) as error:
                    raise SecureStoreError(
                        "A concurrently created protected data key cannot be opened."
                    ) from error
        except Exception:
            try:
                os.unlink(temporary_name)
            except FileNotFoundError:
                pass
            raise
        try:
            os.unlink(temporary_name)
        except FileNotFoundError:
            pass
        return selected_key

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        connection = sqlite3.connect(self.path, timeout=5)
        try:
            connection.execute("PRAGMA journal_mode = WAL")
            connection.execute("PRAGMA secure_delete = ON")
            yield connection
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    def _create_schema(self) -> None:
        with self._connect() as connection:
            connection.executescript(
                """
                CREATE TABLE IF NOT EXISTS accounts (
                    account_id TEXT PRIMARY KEY,
                    encrypted_record BLOB NOT NULL,
                    failed_attempts INTEGER NOT NULL DEFAULT 0,
                    locked_until REAL NOT NULL DEFAULT 0
                );
                CREATE TABLE IF NOT EXISTS unknown_login_limit (
                    singleton INTEGER PRIMARY KEY CHECK (singleton = 1),
                    failed_attempts INTEGER NOT NULL DEFAULT 0,
                    locked_until REAL NOT NULL DEFAULT 0
                );
                CREATE TABLE IF NOT EXISTS chats (
                    chat_id TEXT NOT NULL,
                    owner_id TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    encrypted_record BLOB NOT NULL,
                    PRIMARY KEY (chat_id, owner_id)
                );
                CREATE TABLE IF NOT EXISTS audit_events (
                    sequence INTEGER PRIMARY KEY AUTOINCREMENT,
                    created_at TEXT NOT NULL,
                    event_type TEXT NOT NULL,
                    actor_id TEXT NOT NULL,
                    details_json TEXT NOT NULL,
                    previous_hash TEXT NOT NULL,
                    event_hash TEXT NOT NULL
                );
                """
            )

    def _derive_key(self, purpose: str) -> bytes:
        return hmac.digest(self._key, b"zirak-ai-secure:" + purpose.encode("ascii"), "sha256")

    def account_id_for(self, username: str) -> str:
        normalized = username.strip().casefold().encode("utf-8")
        return hmac.new(self._derive_key("account-id"), normalized, hashlib.sha256).hexdigest()

    def _seal(self, purpose: str, data: bytes, associated_data: bytes) -> bytes:
        nonce = secrets.token_bytes(12)
        return nonce + AESGCM(self._derive_key(purpose)).encrypt(nonce, data, associated_data)

    def _open(self, purpose: str, encrypted: bytes, associated_data: bytes) -> bytes:
        if len(encrypted) < 28:
            raise SecureStoreError("Encrypted record is truncated.")
        try:
            return AESGCM(self._derive_key(purpose)).decrypt(
                encrypted[:12], encrypted[12:], associated_data
            )
        except InvalidTag as error:
            raise SecureStoreError("Encrypted record authentication failed.") from error

    def _write_audit(
        self,
        connection: sqlite3.Connection,
        event_type: str,
        actor_id: str,
        details: dict[str, str],
    ) -> None:
        created_at = datetime.now(timezone.utc).isoformat(timespec="microseconds")
        details_json = json.dumps(details, sort_keys=True, separators=(",", ":"))
        row = connection.execute(
            "SELECT event_hash FROM audit_events ORDER BY sequence DESC LIMIT 1"
        ).fetchone()
        previous_hash = row[0] if row else "0" * 64
        canonical = json.dumps(
            [created_at, event_type, actor_id, details_json, previous_hash],
            separators=(",", ":"),
        ).encode("utf-8")
        event_hash = hashlib.sha256(canonical).hexdigest()
        connection.execute(
            """
            INSERT INTO audit_events
                (created_at, event_type, actor_id, details_json, previous_hash, event_hash)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (created_at, event_type, actor_id, details_json, previous_hash, event_hash),
        )

    def verify_audit_chain(self) -> bool:
        previous_hash = "0" * 64
        with self._connect() as connection:
            rows = connection.execute(
                """
                SELECT created_at, event_type, actor_id, details_json, previous_hash, event_hash
                FROM audit_events ORDER BY sequence
                """
            ).fetchall()
        for created_at, event_type, actor_id, details_json, stored_previous, stored_hash in rows:
            if stored_previous != previous_hash:
                return False
            canonical = json.dumps(
                [created_at, event_type, actor_id, details_json, stored_previous],
                separators=(",", ":"),
            ).encode("utf-8")
            expected_hash = hashlib.sha256(canonical).hexdigest()
            if not hmac.compare_digest(expected_hash, stored_hash):
                return False
            previous_hash = stored_hash
        return True

    def audit_events(self) -> list[dict[str, str]]:
        with self._connect() as connection:
            rows = connection.execute(
                """
                SELECT created_at, event_type, actor_id, details_json, previous_hash, event_hash
                FROM audit_events ORDER BY sequence
                """
            ).fetchall()
        return [
            {
                "created_at": row[0],
                "event_type": row[1],
                "actor_id": row[2],
                "details": row[3],
                "previous_hash": row[4],
                "event_hash": row[5],
            }
            for row in rows
        ]

    @staticmethod
    def new_chat_id() -> str:
        return str(uuid.uuid4())
