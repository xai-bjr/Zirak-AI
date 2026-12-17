import pytest
from PySide6.QtCore import QObject, QSettings, Signal
from PySide6.QtWidgets import QApplication, QMessageBox as QtMessageBox

from zirak_ai_free import app as free_app
from zirak_ai_free.storage import FreeChatStore


class _FakeOllama(QObject):
    models_loaded = Signal(list)
    token_received = Signal(str)
    failed = Signal(str)
    finished = Signal()

    def __init__(self):
        super().__init__()

    def load_models(self):
        pass

    def cancel(self):
        pass


@pytest.fixture
def qt_app(tmp_path, monkeypatch):
    monkeypatch.setenv("QT_QPA_PLATFORM", "offscreen")
    app = QApplication.instance() or QApplication([])
    app.setApplicationName("Zirak AI Free tests")
    app.setOrganizationName("Zirak AI tests")
    QSettings.setDefaultFormat(QSettings.Format.IniFormat)
    QSettings.setPath(
        QSettings.Format.IniFormat,
        QSettings.Scope.UserScope,
        str(tmp_path / "settings"),
    )
    settings = QSettings()
    settings.clear()
    settings.sync()
    monkeypatch.setattr(free_app, "FreeOllama", _FakeOllama)
    return app


def test_free_window_filters_history_and_remembers_code_language(qt_app, tmp_path):
    store = FreeChatStore(tmp_path / "free.sqlite3")
    first = store.new_chat_id()
    second = store.new_chat_id()
    store.save(first, "C# parser", [{"role": "user", "content": "Parse a file"}])
    store.save(second, "Trip plan", [{"role": "user", "content": "Plan a trip"}])

    window = free_app.FreeWindow(store)
    window.history_search.setText("c#")
    first_index = window.history.findData(first)
    assert first_index >= 0
    assert window.history.findData(second) == -1
    window.history.setCurrentIndex(first_index)

    typescript_index = window.code_language.findData("TypeScript")
    assert typescript_index >= 0
    window.code_language.setCurrentIndex(typescript_index)
    assert QSettings().value("chat/code_language") == "TypeScript"
    assert window.rename_button.isEnabled()
    assert window.delete_button.isEnabled()
    assert window.clear_history_button.isEnabled()

    window._toggle_theme()
    assert QSettings().value("appearance/dark") is False

    window.close()
    qt_app.processEvents()
    restored = free_app.FreeWindow(store)
    assert restored.dark is False
    restored.close()
    qt_app.processEvents()


def test_clear_history_requires_confirmation(qt_app, tmp_path, monkeypatch):
    store = FreeChatStore(tmp_path / "free.sqlite3")
    store.save(store.new_chat_id(), "One", [])
    store.save(store.new_chat_id(), "Two", [])
    window = free_app.FreeWindow(store)
    answers = iter(
        (QtMessageBox.StandardButton.No, QtMessageBox.StandardButton.Yes)
    )

    class FakeMessageBox:
        StandardButton = QtMessageBox.StandardButton

        @staticmethod
        def question(*_args):
            return next(answers)

        @staticmethod
        def warning(*_args):
            raise AssertionError("Unexpected warning")

    monkeypatch.setattr(free_app, "QMessageBox", FakeMessageBox)
    window._clear_history()
    assert len(store.list_chats()) == 2
    window._clear_history()
    assert store.list_chats() == []

    window.close()
    qt_app.processEvents()


def test_document_attachment_is_not_added_until_preview_is_accepted(
    qt_app, tmp_path, monkeypatch
):
    store = FreeChatStore(tmp_path / "free.sqlite3")
    document = tmp_path / "sample.txt"
    document.write_text("<not markup>\n" + ("safe text " * 200), encoding="utf-8")
    window = free_app.FreeWindow(store)
    monkeypatch.setattr(
        free_app.QFileDialog,
        "getOpenFileName",
        lambda *_args: (str(document), ""),
    )
    outcomes = iter(
        (QtMessageBox.StandardButton.No, QtMessageBox.StandardButton.Yes)
    )
    previews = []

    class FakeMessageBox:
        Icon = QtMessageBox.Icon
        StandardButton = QtMessageBox.StandardButton

        def __init__(self, _parent):
            self.values = {}
            previews.append(self)

        def setWindowTitle(self, value):
            self.values["title"] = value

        def setIcon(self, value):
            self.values["icon"] = value

        def setText(self, value):
            self.values["text"] = value

        def setTextFormat(self, value):
            self.values["format"] = value

        def setInformativeText(self, value):
            self.values["informative"] = value

        def setDetailedText(self, value):
            self.values["preview"] = value

        def setStandardButtons(self, value):
            self.values["buttons"] = value

        def setDefaultButton(self, value):
            self.values["default"] = value

        def exec(self):
            return next(outcomes)

        @staticmethod
        def information(*_args):
            raise AssertionError("Unexpected information dialog")

        @staticmethod
        def warning(*_args):
            raise AssertionError("Unexpected warning")

    monkeypatch.setattr(free_app, "QMessageBox", FakeMessageBox)
    window._attach_document()
    assert window.pending_document == ""
    window._attach_document()
    assert window.pending_document.startswith("<not markup>")
    assert previews[0].values["format"] == free_app.Qt.TextFormat.PlainText
    assert "only when you press Send" in previews[0].values["informative"]
    assert previews[0].values["default"] == QtMessageBox.StandardButton.No

    window.close()
    qt_app.processEvents()
