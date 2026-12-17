import pytest

from zirak_ai_free.storage import FreeChatStore


def test_chat_titles_can_be_filtered_renamed_and_deleted(tmp_path):
    store = FreeChatStore(tmp_path / "free.sqlite3")
    first = store.new_chat_id()
    second = store.new_chat_id()
    store.save(first, "C# parser", [{"role": "user", "content": "Make a parser"}])
    store.save(second, "Trip planning", [{"role": "user", "content": "Plan a trip"}])

    assert store.list_chats("c#") == [(first, "C# parser")]
    assert store.list_chats("NO MATCH") == []

    store.rename_chat(first, "Code parser")
    assert store.list_chats("code") == [(first, "Code parser")]

    assert store.delete_chat(first) is True
    assert store.delete_chat(first) is False
    assert store.load(first) is None
    assert store.load(second)["title"] == "Trip planning"


@pytest.mark.parametrize("title", ["", " " * 2, "x" * 121])
def test_chat_rename_rejects_empty_or_oversized_titles(tmp_path, title):
    store = FreeChatStore(tmp_path / "free.sqlite3")
    chat_id = store.new_chat_id()
    store.save(chat_id, "Original", [])

    with pytest.raises(ValueError):
        store.rename_chat(chat_id, title)


def test_renaming_missing_chat_is_an_explicit_error(tmp_path):
    store = FreeChatStore(tmp_path / "free.sqlite3")

    with pytest.raises(LookupError, match="not found"):
        store.rename_chat("missing", "Title")


def test_clear_history_removes_saved_chats_and_reports_count(tmp_path):
    store = FreeChatStore(tmp_path / "free.sqlite3")
    store.save(store.new_chat_id(), "One", [])
    store.save(store.new_chat_id(), "Two", [])

    assert store.clear_history() == 2
    assert store.list_chats() == []
    assert store.clear_history() == 0
