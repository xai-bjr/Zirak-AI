import pytest
from PySide6.QtCore import QCoreApplication

from zirak_ai_secure.auth import AuthService, AuthenticationError
from zirak_ai_secure.crypto import protect_for_current_user, unprotect_for_current_user
from zirak_ai_secure.ollama import MAX_RESPONSE_CHARS, SecureOllamaClient
from zirak_ai_secure.policy import (
    OLLAMA_ENDPOINT,
    NetworkPolicyError,
    StrictOfflinePolicy,
)
from zirak_ai_secure.storage import SecureStore, SecureStoreError


ADMIN_USERNAME = "private-admin-user"
ADMIN_PASSWORD = "Strong-Admin-Pass-42"


def make_services(tmp_path):
    store = SecureStore(tmp_path / "secure.sqlite3", tmp_path / "master.dpapi")
    auth = AuthService(store)
    auth.create_initial_admin(ADMIN_USERNAME, ADMIN_PASSWORD)
    session = auth.authenticate(ADMIN_USERNAME, ADMIN_PASSWORD)
    return store, auth, session


def test_offline_policy_allows_only_fixed_loopback_endpoint():
    assert StrictOfflinePolicy.endpoint() == OLLAMA_ENDPOINT
    assert StrictOfflinePolicy.validate_endpoint(OLLAMA_ENDPOINT) == OLLAMA_ENDPOINT
    for endpoint in (
        "https://127.0.0.1:11434",
        "http://localhost:11434",
        "http://192.168.1.10:11434",
        "http://127.0.0.1:11435",
        "http://user:pass@127.0.0.1:11434",
        "http://127.0.0.1:11434/redirect",
        "http://127.0.0.1:bad",
    ):
        with pytest.raises(NetworkPolicyError):
            StrictOfflinePolicy.validate_endpoint(endpoint)


def test_ollama_client_disables_proxies_and_caps_streamed_output():
    app = QCoreApplication.instance() or QCoreApplication([])
    client = SecureOllamaClient()
    tokens = []
    errors = []
    client.token_received.connect(tokens.append)
    client.failed.connect(errors.append)
    client._handle_line(
        (
            '{"message":{"content":"'
            + ("x" * (MAX_RESPONSE_CHARS + 1))
            + '"}}'
        ).encode("utf-8")
    )

    assert client._manager.proxy().type().name == "NoProxy"
    assert sum(map(len, tokens)) == MAX_RESPONSE_CHARS
    assert errors == ["Local response exceeded the 100,000-character limit."]
    assert app is not None


def test_dpapi_protects_and_restores_key_for_current_user():
    key = b"test-key-material" * 2
    protected = protect_for_current_user(key)
    assert protected != key
    assert unprotect_for_current_user(protected) == key


def test_chat_is_encrypted_and_round_trips(tmp_path):
    store, auth, session = make_services(tmp_path)
    chat_id = store.new_chat_id()
    title = "PRIVATE TITLE"
    messages = [{"role": "user", "content": "PRIVATE PROMPT"}]

    auth.save_chat(session, chat_id, title, messages)

    database_bytes = store.path.read_bytes()
    assert b"PRIVATE TITLE" not in database_bytes
    assert b"PRIVATE PROMPT" not in database_bytes
    assert ADMIN_USERNAME.encode("utf-8") not in database_bytes
    assert ADMIN_PASSWORD.encode("utf-8") not in database_bytes
    assert auth.load_chat(session, chat_id) == {
        "title": title,
        "messages": messages,
    }


def test_tampered_chat_ciphertext_fails_authentication(tmp_path):
    store, auth, session = make_services(tmp_path)
    chat_id = store.new_chat_id()
    auth.save_chat(
        session, chat_id, "Title", [{"role": "user", "content": "secret"}]
    )
    with store._connect() as connection:
        connection.execute(
            "UPDATE chats SET encrypted_record = ? WHERE chat_id = ?",
            (b"x" * 64, chat_id),
        )

    with pytest.raises(SecureStoreError, match="authentication failed"):
        auth.load_chat(session, chat_id)


def test_missing_key_with_existing_database_fails_closed(tmp_path):
    database = tmp_path / "secure.sqlite3"
    key_path = tmp_path / "master.dpapi"
    SecureStore(database, key_path)
    key_path.unlink()

    with pytest.raises(SecureStoreError, match="key is missing"):
        SecureStore(database, key_path)


def test_admin_roles_and_chat_isolation(tmp_path):
    _, auth, admin = make_services(tmp_path)
    auth.create_account(admin, "viewer", "Read-Only-Pass-42!", "read_only")
    viewer = auth.authenticate("viewer", "Read-Only-Pass-42!")
    chat_id = "6c13ed07-827f-48fa-b41c-5f28a555df0b"
    auth.save_chat(admin, chat_id, "Admin chat", [{"role": "user", "content": "private"}])

    assert auth.list_accounts(admin) == [
        {"username": ADMIN_USERNAME, "role": "admin"},
        {"username": "viewer", "role": "read_only"},
    ]
    with pytest.raises(AuthenticationError, match="not permitted"):
        auth.create_account(viewer, "another", "Another-User-Pass-43!", "standard_user")
    with pytest.raises(AuthenticationError, match="not permitted"):
        auth.save_chat(viewer, chat_id, "Title", [])
    assert auth.list_chats(viewer) == []
    assert auth.load_chat(viewer, chat_id) is None


def test_failed_logins_lock_account_and_audit_chain_verifies(tmp_path):
    store, auth, _ = make_services(tmp_path)
    for _ in range(5):
        with pytest.raises(AuthenticationError, match="Invalid user name or password"):
            auth.authenticate(ADMIN_USERNAME, "Wrong-Password-42!")

    with pytest.raises(AuthenticationError, match="temporarily unavailable"):
        auth.authenticate(ADMIN_USERNAME, ADMIN_PASSWORD)
    assert store.verify_audit_chain()
    event_types = [event["event_type"] for event in store.audit_events()]
    assert event_types.count("login_failed") == 5
    assert "login_throttled" in event_types


def test_account_lockout_resets_after_lock_period(tmp_path):
    store, auth, _ = make_services(tmp_path)
    for _ in range(5):
        with pytest.raises(AuthenticationError):
            auth.authenticate(ADMIN_USERNAME, "Wrong-Password-42!")
    with store._connect() as connection:
        connection.execute(
            "UPDATE accounts SET locked_until = 1 WHERE account_id = ?",
            (store.account_id_for(ADMIN_USERNAME),),
        )

    with pytest.raises(AuthenticationError, match="Invalid user name or password"):
        auth.authenticate(ADMIN_USERNAME, "Wrong-Password-42!")
    with store._connect() as connection:
        failures, locked_until = connection.execute(
            "SELECT failed_attempts, locked_until FROM accounts WHERE account_id = ?",
            (store.account_id_for(ADMIN_USERNAME),),
        ).fetchone()
    assert failures == 1
    assert locked_until == 0


def test_unknown_user_attempts_are_throttled(tmp_path):
    store, auth, _ = make_services(tmp_path)
    for _ in range(5):
        with pytest.raises(AuthenticationError, match="Invalid user name or password"):
            auth.authenticate("missing-user", "Wrong-Password-42!")

    with pytest.raises(AuthenticationError, match="Invalid user name or password"):
        auth.authenticate("another-missing-user", "Wrong-Password-42!")
    with store._connect() as connection:
        connection.execute(
            "UPDATE unknown_login_limit SET locked_until = 1 WHERE singleton = 1"
        )
    with pytest.raises(AuthenticationError, match="Invalid user name or password"):
        auth.authenticate("missing-user", "Wrong-Password-42!")
    with store._connect() as connection:
        failures, locked_until = connection.execute(
            "SELECT failed_attempts, locked_until FROM unknown_login_limit WHERE singleton = 1"
        ).fetchone()
    assert failures == 1
    assert locked_until == 0


def test_audit_chain_detects_tampered_event(tmp_path):
    store, _, _ = make_services(tmp_path)
    with store._connect() as connection:
        connection.execute(
            "UPDATE audit_events SET event_hash = ? WHERE sequence = 1", ("0" * 64,)
        )
    assert not store.verify_audit_chain()


def test_session_expiry_and_password_change(tmp_path):
    _, auth, session = make_services(tmp_path)
    auth.change_password(session, ADMIN_PASSWORD, "New-Admin-Password-43!")
    auth.logout(session)
    replacement = auth.authenticate(ADMIN_USERNAME, "New-Admin-Password-43!")
    replacement.expires_at = 0
    with pytest.raises(AuthenticationError, match="expired"):
        auth.require_role(replacement, {"admin"})


def test_chat_input_rejects_invalid_role_and_oversized_content(tmp_path):
    _, auth, session = make_services(tmp_path)
    with pytest.raises(ValueError, match="invalid or exceeds"):
        auth.save_chat(
            session,
            "6c13ed07-827f-48fa-b41c-5f28a555df0b",
            "Title",
            [{"role": "system", "content": "not permitted"}],
        )
    with pytest.raises(ValueError, match="invalid or exceeds"):
        auth.save_chat(
            session,
            "6c13ed07-827f-48fa-b41c-5f28a555df0b",
            "Title",
            [None],
        )
