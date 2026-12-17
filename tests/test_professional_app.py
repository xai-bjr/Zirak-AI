import pytest
from PySide6.QtCore import QSettings, QObject, QPoint, Qt, Signal
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QSplitter

from zirak_ai_free import app as free_app
from zirak_ai_free.storage import FreeChatStore
from zirak_ai_professional.app import ProfessionalWindow, professional_data_directory
from shared_core.editions import Feature


class _FakeOllama(QObject):
    models_loaded = Signal(list)
    model_details_loaded = Signal(list)
    token_received = Signal(str)
    failed = Signal(str)
    finished = Signal()

    def load_models(self):
        pass

    def cancel(self):
        pass


@pytest.fixture
def qt_app(tmp_path, monkeypatch):
    monkeypatch.setenv("QT_QPA_PLATFORM", "offscreen")
    app = QApplication.instance() or QApplication([])
    app.setApplicationName("Zirak AI Professional tests")
    app.setOrganizationName("Zirak AI Professional tests")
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


def test_professional_launches_with_separate_identity_and_storage(
    qt_app, tmp_path, monkeypatch
):
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path / "profile"))
    window = ProfessionalWindow()

    assert window.windowTitle() == "Zirak AI Professional"
    assert window.policy.product_name == "Professional"
    assert window.policy.version == "2.0.0"
    assert window.policy.allows(Feature.ADVANCED_DOCUMENTS)
    assert window.policy.allows(Feature.OLLAMA_MODEL_DOWNLOAD)
    assert not window.policy.allows(Feature.ONLINE_SEARCH)
    assert not window.policy.allows(Feature.SPREADSHEET_GENERATION)
    assert window.pull_button.isHidden()
    assert window.refresh_models_button.isHidden()
    assert window.stop_pull_button.isHidden()
    assert window.store.path == (
        tmp_path / "profile" / "Zirak AI Professional" / "chats.sqlite3"
    )
    assert professional_data_directory().name == "Zirak AI Professional"
    assert window._document_filter().find("*.pdf") >= 0
    assert window._document_filter().find("*.docx") >= 0
    assert window._document_filter().find("*.xlsx") >= 0
    assert window.code_language.findData("TypeScript") >= 0
    assert window.code_language.findData("Python") >= 0
    assert window.code_role.findData("three_d") >= 0
    assert window.workspace_pages.count() == 4
    window._models_loaded(["qwen2.5:1.5b", "local-coder"])
    window._model_details_loaded(
        [
            {"name": "qwen2.5:1.5b", "size": 1_000_000_000},
            {"name": "local-coder", "size": 12_000_000_000},
        ]
    )
    assert window.connection_badge.text() == "●  OLLAMA ONLINE"
    assert window.model_count_label.text() == "2 model(s)"
    assert "qwen2.5:1.5b" in window.installed_models.item(0).text()
    assert "MB" in window.installed_models.item(0).text()
    assert "reasonable fit" in window.model_guidance.text()
    assert "OLLAMA_MODELS" in window.model_storage_note.text()
    window._model_download_progress("downloading · 25%")
    assert window.model_progress.value() == 25
    window._model_download_progress("verifying model")
    assert window.model_progress.minimum() == 0
    assert window.model_progress.maximum() == 0
    window.messages = [
        {"role": "user", "content": "Keep the UI responsive."},
        {"role": "assistant", "content": ""},
    ]
    window._render_messages()
    monkeypatch.setattr(
        window,
        "_render_messages",
        lambda: pytest.fail("Streaming should append tokens without rerendering history."),
    )
    window._token_received("First ")
    window._token_received("second.")
    assert window.messages[-1]["content"] == "First second."
    assert window.transcript.toPlainText().endswith("First second.")
    window.documents_nav.click()
    assert window.workspace_pages.currentIndex() == 1
    window.models_nav.click()
    assert window.workspace_pages.currentIndex() == 2
    window.productivity_nav.click()
    assert window.workspace_pages.currentIndex() == 3
    window._remove_document_context()
    assert window.pending_document == ""

    window.productivity_nav.click()
    assert window.workspace_pages.currentIndex() == 3
    window.scene_shape.setCurrentText("Torus")
    assert window.scene_view.shape == "Torus"
    yaw_before = window.scene_view.yaw
    QTest.mousePress(window.scene_view, Qt.MouseButton.LeftButton, pos=QPoint(200, 150))
    QTest.mouseMove(window.scene_view, QPoint(240, 170))
    QTest.mouseRelease(window.scene_view, Qt.MouseButton.LeftButton, pos=QPoint(240, 170))
    assert window.scene_view.yaw != yaw_before
    window.ask_scene_button.click()
    assert window.workspace_pages.currentIndex() == 0
    assert window.code_role.currentData() == "three_d"
    assert window.code_language.currentData() == "JavaScript"
    assert "Three.js torus scene" in window.composer.toPlainText()
    request = window._build_request_content(window.composer.toPlainText())
    assert "Three.js" in request
    assert "JavaScript" in request
    assert not (tmp_path / "profile" / "Zirak AI Free" / "chats.sqlite3").exists()

    window._toggle_theme()
    assert "QFrame#workspaceSidebar" in window.styleSheet()
    assert window.theme_button.text() == "Dark theme"

    window.close()
    qt_app.processEvents()


def test_professional_can_use_an_isolated_test_store(qt_app, tmp_path):
    store = FreeChatStore(tmp_path / "pro-test.sqlite3")
    window = ProfessionalWindow(store=store)
    assert window.store is store
    assert window.policy.product_name == "Professional"
    window.close()
    qt_app.processEvents()


def test_professional_workspace_has_searchable_history_and_truthful_inspector(
    qt_app, tmp_path
):
    store = FreeChatStore(tmp_path / "pro-workspace.sqlite3")
    chat_id = store.new_chat_id()
    store.save(
        chat_id,
        "Project planning",
        [{"role": "user", "content": "Help me plan the project."}],
    )
    window = ProfessionalWindow(store=store)
    qt_app.processEvents()

    splitter = window.findChild(QSplitter, "workspaceSplitter")
    assert splitter is not None
    assert splitter.count() == 3
    assert window.workspace_pages.count() == 4
    assert window.recent_chats.count() == 1
    assert window.recent_chats.item(0).text() == "Project planning"
    assert "plaintext" in window.privacy_storage.text().lower()
    assert "not available" in window.privacy_lock.text().lower()
    assert "encrypted" not in window.privacy_storage.text().lower()
    assert not window.welcome_panel.isHidden()
    assert window.transcript.isHidden()
    assert not window.copy_button.isEnabled()

    window.recent_chats.setCurrentRow(0)
    qt_app.processEvents()
    assert window.messages[0]["content"] == "Help me plan the project."
    assert window.inspector_title.text() == "Project planning"
    assert window.welcome_panel.isHidden()
    assert not window.transcript.isHidden()
    assert window.copy_button.isEnabled()

    window.history_search.setText("missing")
    assert window.recent_chats.count() == 0
    window.close()
    qt_app.processEvents()
