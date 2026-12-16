import json
import sqlite3
import time
import uuid
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerifyMismatchError

from .storage import SecureStore


SESSION_MINUTES = 15
LOCKOUT_THRESHOLD = 5
LOCKOUT_SECONDS = 15 * 60
VALID_ROLES = {"admin", "standard_user", "read_only"}


class AuthenticationError(ValueError):
    pass


@dataclass
class Session:
    session_id: str
    account_id: str
    username: str
    role: str
    expires_at: float


class AuthService:
    def __init__(self, store: SecureStore) -> None:
        self.store = store
        self._hasher = PasswordHasher(time_cost=2, memory_cost=19_456, parallelism=1)
        self._sessions: dict[str, Session] = {}
        self._dummy_hash = self._hasher.hash("not-a-real-user-password")

    def has_accounts(self) -> bool:
        with self.store._connect() as connection:
            return connection.execute("SELECT 1 FROM accounts LIMIT 1").fetchone() is not None

    @staticmethod
    def _validate_credentials(username: str, password: str) -> tuple[str, str]:
        username = username.strip()
        if not 3 <= len(username) <= 64 or any(ord(char) < 32 for char in username):
            raise AuthenticationError("User names must contain 3 to 64 printable characters.")
        if not 12 <= len(password) <= 1024:
            raise AuthenticationError("Passwords must be between 12 and 1024 characters.")
        if sum(
            (
                any(char.islower() for char in password),
                any(char.isupper() for char in password),
                any(char.isdigit() for char in password),
                any(not char.isalnum() for char in password),
            )
        ) < 3:
            raise AuthenticationError(
                "Use at least three of: lowercase, uppercase, digits, and symbols."
            )
        return username, password

    def _encrypt_account(self, account_id: str, record: dict[str, str]) -> bytes:
        data = json.dumps(record, sort_keys=True, separators=(",", ":")).encode("utf-8")
        return self.store._seal("account", data, account_id.encode("ascii"))

    def _decrypt_account(self, account_id: str, encrypted: bytes) -> dict[str, str]:
        data = self.store._open("account", encrypted, account_id.encode("ascii"))
        record = json.loads(data.decode("utf-8"))
        if not isinstance(record, dict):
            raise AuthenticationError("The encrypted account record is invalid.")
        return record

    def _create_account(
        self, username: str, password: str, role: str, actor_id: str | None = None
    ) -> str:
        username, password = self._validate_credentials(username, password)
        if role not in VALID_ROLES:
            raise AuthenticationError("Choose a supported account role.")
        account_id = self.store.account_id_for(username)
        record = {
            "username": username,
            "role": role,
            "password_hash": self._hasher.hash(password),
        }
        with self.store._connect() as connection:
            connection.execute(
                "INSERT INTO accounts (account_id, encrypted_record) VALUES (?, ?)",
                (account_id, self._encrypt_account(account_id, record)),
            )
            self.store._write_audit(
                connection, "account_created", actor_id or account_id, {"role": role}
            )
        return account_id

    def create_initial_admin(self, username: str, password: str) -> None:
        if self.has_accounts():
            raise AuthenticationError("Initial administrator setup has already been completed.")
        try:
            self._create_account(username, password, "admin")
        except sqlite3.IntegrityError as error:
            raise AuthenticationError("Initial administrator setup has already been completed.") from error

    def create_account(
        self, session: Session, username: str, password: str, role: str
    ) -> None:
        self.require_role(session, {"admin"})
        try:
            self._create_account(username, password, role, session.account_id)
        except sqlite3.IntegrityError as error:
            raise AuthenticationError("That user name is already in use.") from error

    def authenticate(self, username: str, password: str) -> Session:
        normalized = username.strip()
        if not normalized or len(normalized) > 64:
            normalized = "invalid-account"
        candidate = password if isinstance(password, str) and len(password) <= 1024 else ""
        account_id = self.store.account_id_for(normalized)
        with self.store._connect() as connection:
            row = connection.execute(
                "SELECT encrypted_record, failed_attempts, locked_until "
                "FROM accounts WHERE account_id = ?",
                (account_id,),
            ).fetchone()

        if row is None:
            self._authenticate_unknown(account_id, candidate)
            raise AuthenticationError("Invalid user name or password.")

        encrypted_record, failed_attempts, locked_until = row
        record = self._decrypt_account(account_id, encrypted_record)
        password_matches = self._verify_password(record["password_hash"], candidate)
        if locked_until > time.time():
            self._audit_auth("login_throttled", account_id)
            raise AuthenticationError("Login temporarily unavailable. Try again later.")
        if not password_matches:
            self._record_failed_login(account_id, failed_attempts, locked_until)
            self._audit_auth("login_failed", account_id)
            raise AuthenticationError("Invalid user name or password.")

        with self.store._connect() as connection:
            connection.execute(
                "UPDATE accounts SET failed_attempts = 0, locked_until = 0 WHERE account_id = ?",
                (account_id,),
            )
            self.store._write_audit(connection, "login_succeeded", account_id, {})
        session = Session(
            session_id=str(uuid.uuid4()),
            account_id=account_id,
            username=record["username"],
            role=record["role"],
            expires_at=time.time() + SESSION_MINUTES * 60,
        )
        self._sessions[session.session_id] = session
        return session

    def _authenticate_unknown(self, account_id: str, candidate: str) -> None:
        with self.store._connect() as connection:
            row = connection.execute(
                "SELECT failed_attempts, locked_until FROM unknown_login_limit "
                "WHERE singleton = 1"
            ).fetchone()
            failed_attempts, locked_until = row or (0, 0)
            if locked_until > time.time():
                self._verify_password(self._dummy_hash, candidate)
                return
            self._verify_password(self._dummy_hash, candidate)
            now = time.time()
            if locked_until:
                failed_attempts = 0
            failures = failed_attempts + 1
            new_lock = now + LOCKOUT_SECONDS if failures >= LOCKOUT_THRESHOLD else 0
            connection.execute(
                """
                INSERT INTO unknown_login_limit (singleton, failed_attempts, locked_until)
                VALUES (1, ?, ?)
                ON CONFLICT(singleton) DO UPDATE SET
                    failed_attempts = excluded.failed_attempts,
                    locked_until = excluded.locked_until
                """,
                (failures, new_lock),
            )
            if new_lock:
                self.store._write_audit(
                    connection, "unknown_login_throttled", account_id, {}
                )
            else:
                self.store._write_audit(connection, "login_failed", account_id, {})

    def _verify_password(self, stored_hash: str, password: str) -> bool:
        try:
            return self._hasher.verify(stored_hash, password)
        except (VerifyMismatchError, InvalidHashError, ValueError):
            return False

    def _record_failed_login(
        self, account_id: str, failed_attempts: int, locked_until: float
    ) -> None:
        now = time.time()
        if locked_until:
            failed_attempts = 0
        failures = failed_attempts + 1
        new_lock = now + LOCKOUT_SECONDS if failures >= LOCKOUT_THRESHOLD else 0
        with self.store._connect() as connection:
            connection.execute(
                "UPDATE accounts SET failed_attempts = ?, locked_until = ? WHERE account_id = ?",
                (failures, new_lock, account_id),
            )

    def _audit_auth(self, event_type: str, account_id: str) -> None:
        with self.store._connect() as connection:
            self.store._write_audit(connection, event_type, account_id, {})

    def _active_session(self, session: Session) -> Session:
        active = self._sessions.get(session.session_id)
        if (
            active is None
            or active.account_id != session.account_id
            or active.expires_at <= time.time()
        ):
            self._sessions.pop(session.session_id, None)
            raise AuthenticationError("Your session has expired. Sign in again.")
        return active

    def require_role(self, session: Session, roles: set[str]) -> Session:
        active = self._active_session(session)
        if active.role not in roles:
            raise AuthenticationError("This account is not permitted to perform that action.")
        return active

    def touch(self, session: Session) -> bool:
        try:
            active = self._active_session(session)
        except AuthenticationError:
            return False
        active.expires_at = time.time() + SESSION_MINUTES * 60
        session.expires_at = active.expires_at
        return True

    def logout(self, session: Session) -> None:
        active = self._sessions.pop(session.session_id, None)
        if active:
            self._audit_auth("logout", active.account_id)

    def change_password(
        self, session: Session, current_password: str, new_password: str
    ) -> None:
        active = self._active_session(session)
        _, new_password = self._validate_credentials(active.username, new_password)
        with self.store._connect() as connection:
            row = connection.execute(
                "SELECT encrypted_record FROM accounts WHERE account_id = ?",
                (active.account_id,),
            ).fetchone()
            if row is None:
                raise AuthenticationError("The account no longer exists.")
            record = self._decrypt_account(active.account_id, row[0])
            if not self._verify_password(record["password_hash"], current_password):
                raise AuthenticationError("The current password is incorrect.")
            record["password_hash"] = self._hasher.hash(new_password)
            connection.execute(
                "UPDATE accounts SET encrypted_record = ?, failed_attempts = 0, locked_until = 0 "
                "WHERE account_id = ?",
                (self._encrypt_account(active.account_id, record), active.account_id),
            )
            self.store._write_audit(
                connection, "password_changed", active.account_id, {}
            )

    def list_accounts(self, session: Session) -> list[dict[str, str]]:
        self.require_role(session, {"admin"})
        with self.store._connect() as connection:
            rows = connection.execute(
                "SELECT account_id, encrypted_record FROM accounts ORDER BY account_id"
            ).fetchall()
        result = []
        for account_id, encrypted in rows:
            record = self._decrypt_account(account_id, encrypted)
            result.append({"username": record["username"], "role": record["role"]})
        return sorted(result, key=lambda account: account["username"].casefold())

    def save_chat(
        self,
        session: Session,
        chat_id: str,
        title: str,
        messages: list[dict[str, str]],
    ) -> None:
        self.require_role(session, {"admin", "standard_user"})
        try:
            uuid.UUID(chat_id)
        except ValueError as error:
            raise ValueError("Invalid conversation identifier.") from error
        if not isinstance(title, str) or len(title) > 160:
            raise ValueError("Conversation titles are limited to 160 characters.")
        if not isinstance(messages, list) or len(messages) > 2000 or any(
            not isinstance(item, dict)
            or item.get("role") not in {"user", "assistant"}
            or not isinstance(item.get("content"), str)
            or len(item["content"]) > 100_000
            for item in messages
        ):
            raise ValueError("Conversation content is invalid or exceeds its size limit.")
        record = json.dumps(
            {"title": title, "messages": messages},
            ensure_ascii=False,
            separators=(",", ":"),
        ).encode("utf-8")
        if len(record) > 2_000_000:
            raise ValueError("Conversation exceeds the 2 MB storage limit.")
        aad = f"{session.account_id}:{chat_id}".encode("ascii")
        encrypted = self.store._seal("chat", record, aad)
        updated_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
        with self.store._connect() as connection:
            connection.execute(
                """
                INSERT INTO chats (chat_id, owner_id, updated_at, encrypted_record)
                VALUES (?, ?, ?, ?)
                ON CONFLICT(chat_id, owner_id) DO UPDATE SET
                    updated_at = excluded.updated_at,
                    encrypted_record = excluded.encrypted_record
                """,
                (chat_id, session.account_id, updated_at, encrypted),
            )

    def list_chats(self, session: Session) -> list[dict[str, str]]:
        self.require_role(session, {"admin", "standard_user", "read_only"})
        with self.store._connect() as connection:
            rows = connection.execute(
                """
                SELECT chat_id, updated_at, encrypted_record
                FROM chats WHERE owner_id = ? ORDER BY updated_at DESC LIMIT 200
                """,
                (session.account_id,),
            ).fetchall()
        result = []
        for chat_id, updated_at, encrypted in rows:
            aad = f"{session.account_id}:{chat_id}".encode("ascii")
            record = json.loads(self.store._open("chat", encrypted, aad).decode("utf-8"))
            result.append(
                {"id": chat_id, "title": record["title"], "updated_at": updated_at}
            )
        return result

    def load_chat(self, session: Session, chat_id: str) -> dict[str, object] | None:
        self.require_role(session, {"admin", "standard_user", "read_only"})
        with self.store._connect() as connection:
            row = connection.execute(
                "SELECT encrypted_record FROM chats WHERE chat_id = ? AND owner_id = ?",
                (chat_id, session.account_id),
            ).fetchone()
        if row is None:
            return None
        aad = f"{session.account_id}:{chat_id}".encode("ascii")
        return json.loads(self.store._open("chat", row[0], aad).decode("utf-8"))

    def delete_chat(self, session: Session, chat_id: str) -> None:
        self.require_role(session, {"admin", "standard_user"})
        with self.store._connect() as connection:
            connection.execute(
                "DELETE FROM chats WHERE chat_id = ? AND owner_id = ?",
                (chat_id, session.account_id),
            )
