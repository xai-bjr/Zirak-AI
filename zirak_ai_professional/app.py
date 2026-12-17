import os
import sys
import sqlite3
from pathlib import Path

from PySide6.QtCore import QSettings, Qt
from PySide6.QtGui import QAction
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QSplitter,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from shared_core.editions import EditionId, Feature
from shared_core.launch_notice import show_first_launch_welcome
from zirak_ai_free.app import FreeWindow
from zirak_ai_free.storage import FreeChatStore

from .documents import extract_document_text
from .studio import (
    CODE_ROLES,
    Scene3DWidget,
    detect_total_memory_bytes,
    format_model_size,
    model_hardware_guidance,
    prompt_with_code_role,
)


def professional_data_directory() -> Path:
    root = os.environ.get("LOCALAPPDATA")
    if not root:
        raise OSError(
            "LOCALAPPDATA is not available; Zirak AI Professional requires a Windows profile."
        )
    return Path(root) / "Zirak AI Professional"


class ProfessionalWindow(FreeWindow):
    def __init__(self, store: FreeChatStore | None = None) -> None:
        if store is None:
            store = FreeChatStore(
                professional_data_directory() / "chats.sqlite3"
            )
        super().__init__(store=store, edition=EditionId.PROFESSIONAL)
        self.brand_label.setText(
            "<b>Zirak AI Professional</b> · Local AI studio"
        )
        self.setMinimumSize(1180, 760)
        self.resize(1440, 900)
        self.refresh_models_button.hide()
        self.pull_button.hide()
        self.stop_pull_button.hide()
        self.transcript.setPlaceholderText(
            "Select a model, attach a supported document if useful, and start a conversation."
        )
        self.composer.setPlaceholderText(
            "Message your local model…"
        )
        self._add_code_role_picker()
        self._build_professional_workspace()
        self._create_application_menus()
        self.client.model_details_loaded.connect(self._model_details_loaded)
        self._refresh_model_inventory()
        self._refresh_recent_chats()

    def _add_code_role_picker(self) -> None:
        layout = self.centralWidget().layout()
        row = QHBoxLayout()
        label = QLabel("Build focus")
        self.code_role = QComboBox(self.centralWidget())
        self.code_role.setObjectName("codeRole")
        self.code_role.setAccessibleName("Programming task profile")
        self.code_role.setToolTip(
            "A prompt preference for one local model, not separate language agents."
        )
        for key, (title, language, _guidance) in CODE_ROLES.items():
            self.code_role.addItem(f"{title}  ·  {language}", key)
        saved_role = str(self.settings.value("professional/code_role", "logic"))
        index = self.code_role.findData(saved_role)
        self.code_role.setCurrentIndex(max(0, index))
        self.code_role.currentIndexChanged.connect(self._code_role_changed)
        row.addWidget(label)
        row.addWidget(self.code_role)
        row.addStretch(1)
        row.addWidget(
            QLabel("One local model · role and language are prompt guidance")
        )
        layout.insertLayout(5, row)
        self._code_role_changed(self.code_role.currentIndex())

    def _code_role_changed(self, index: int) -> None:
        role = str(self.code_role.itemData(index) or "logic")
        self.settings.setValue("professional/code_role", role)
        self.settings.sync()
        _title, language, _guidance = CODE_ROLES[role]
        language_index = self.code_language.findData(language)
        if language_index < 0:
            language_index = self.code_language.findText(language)
        if language_index >= 0:
            self.code_language.setCurrentIndex(language_index)

    def _build_professional_workspace(self) -> None:
        legacy_page = self.takeCentralWidget()
        self.workspace = QWidget()
        workspace_layout = QHBoxLayout(self.workspace)
        workspace_layout.setContentsMargins(0, 0, 0, 0)
        workspace_layout.setSpacing(0)

        sidebar = QFrame()
        sidebar.setObjectName("workspaceSidebar")
        sidebar.setMinimumWidth(220)
        sidebar.setMaximumWidth(290)
        sidebar_layout = QVBoxLayout(sidebar)
        sidebar_layout.setContentsMargins(18, 22, 16, 16)
        sidebar_layout.setSpacing(9)
        self.brand_label.setObjectName("sidebarBrand")
        self.brand_label.setText("✦  ZIRAK AI")
        sidebar_layout.addWidget(self.brand_label)
        tagline = QLabel("PROFESSIONAL STUDIO")
        tagline.setObjectName("sidebarTagline")
        sidebar_layout.addWidget(tagline)
        sidebar_layout.addSpacing(14)
        self.new_chat_button.setObjectName("newConversationButton")
        self.new_chat_button.setMinimumHeight(42)
        sidebar_layout.addWidget(self.new_chat_button)
        sidebar_layout.addSpacing(12)
        section_label = QLabel("WORKSPACES")
        section_label.setObjectName("sidebarTagline")
        sidebar_layout.addWidget(section_label)
        self.chat_nav = self._nav_button("◈   Chat")
        self.chat_nav.clicked.connect(lambda: self._show_workspace_page(0))
        sidebar_layout.addWidget(self.chat_nav)
        self.documents_nav = self._nav_button("▤   Documents")
        self.documents_nav.clicked.connect(lambda: self._show_workspace_page(1))
        sidebar_layout.addWidget(self.documents_nav)
        self.models_nav = self._nav_button("◉   Models")
        self.models_nav.clicked.connect(lambda: self._show_workspace_page(2))
        sidebar_layout.addWidget(self.models_nav)
        self.productivity_nav = self._nav_button("◇   3D Studio")
        self.productivity_nav.clicked.connect(lambda: self._show_workspace_page(3))
        sidebar_layout.addWidget(self.productivity_nav)
        sidebar_layout.addSpacing(18)
        history_heading = QLabel("RECENT CONVERSATIONS")
        history_heading.setObjectName("sidebarTagline")
        sidebar_layout.addWidget(history_heading)
        self.history_search.setObjectName("historySearch")
        self.history_search.setPlaceholderText("Search conversations")
        sidebar_layout.addWidget(self.history_search)
        self.recent_chats = QListWidget()
        self.recent_chats.setObjectName("recentConversations")
        self.recent_chats.setAccessibleName("Recent conversations")
        self.recent_chats.currentItemChanged.connect(self._recent_chat_selected)
        sidebar_layout.addWidget(self.recent_chats, 1)

        sidebar_layout.addStretch(1)
        local_note = QLabel("●  LOCAL OLLAMA\n127.0.0.1 · this PC")
        local_note.setObjectName("localModeNote")
        local_note.setWordWrap(True)
        sidebar_layout.addWidget(local_note)

        chat_page = self._create_chat_page()

        self.workspace_pages = QStackedWidget()
        self.workspace_pages.addWidget(chat_page)
        self.workspace_pages.addWidget(self._create_documents_page())
        self.workspace_pages.addWidget(self._create_models_page())
        self.workspace_pages.addWidget(self._create_3d_page())
        self.workspace_pages.setObjectName("workspacePages")

        inspector = self._create_inspector()
        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.setObjectName("workspaceSplitter")
        splitter.setChildrenCollapsible(False)
        splitter.addWidget(sidebar)
        splitter.addWidget(self.workspace_pages)
        splitter.addWidget(inspector)
        splitter.setStretchFactor(0, 0)
        splitter.setStretchFactor(1, 1)
        splitter.setStretchFactor(2, 0)
        splitter.setSizes([250, 820, 285])
        workspace_layout.addWidget(splitter)

        # Retain the hidden controls used by FreeWindow's Ollama worker callbacks.
        self.history.setParent(self.workspace)
        self.history.hide()
        hidden_controls = QWidget(self.workspace)
        for control in (self.refresh_models_button, self.pull_button, self.stop_pull_button):
            control.setParent(hidden_controls)
            control.hide()
        hidden_controls.hide()
        self.setCentralWidget(self.workspace)
        legacy_page.deleteLater()
        self._show_workspace_page(0)
        self._apply_professional_theme()
        self._sync_chat_surface()

    @staticmethod
    def _nav_button(text: str) -> QPushButton:
        button = QPushButton(text)
        button.setCheckable(True)
        button.setObjectName("workspaceNav")
        button.setMinimumHeight(44)
        return button

    def _create_chat_page(self) -> QWidget:
        page = QWidget()
        page.setObjectName("chatWorkspace")
        layout = QVBoxLayout(page)
        layout.setContentsMargins(26, 20, 26, 18)
        layout.setSpacing(12)

        toolbar = QHBoxLayout()
        model_label = QLabel("MODEL")
        model_label.setObjectName("toolbarLabel")
        toolbar.addWidget(model_label)
        self.models.setMinimumWidth(180)
        self.models.setMaximumWidth(340)
        toolbar.addWidget(self.models, 1)
        self.connection_badge = QLabel("●  CHECKING OLLAMA")
        self.connection_badge.setObjectName("localBadge")
        self.connection_badge.setProperty("connectionState", "checking")
        toolbar.addWidget(self.connection_badge)
        manage_models = QPushButton("Manage")
        manage_models.setObjectName("toolbarAction")
        manage_models.clicked.connect(lambda: self._show_workspace_page(2))
        toolbar.addWidget(manage_models)
        layout.addLayout(toolbar)

        profile_row = QHBoxLayout()
        profile_row.addWidget(QLabel("Build focus"))
        profile_row.addWidget(self.code_role)
        profile_row.addSpacing(12)
        profile_row.addWidget(QLabel("Language"))
        profile_row.addWidget(self.code_language)
        profile_row.addStretch(1)
        profile_row.addWidget(QLabel("Prompt guidance · model output may vary"))
        layout.addLayout(profile_row)

        self.welcome_panel = QWidget()
        self.welcome_panel.setObjectName("welcomePanel")
        welcome_layout = QVBoxLayout(self.welcome_panel)
        welcome_layout.setContentsMargins(18, 26, 18, 18)
        welcome_layout.setSpacing(12)
        welcome_layout.addStretch(1)
        emblem = QLabel("✦")
        emblem.setObjectName("welcomeEmblem")
        emblem.setAlignment(Qt.AlignmentFlag.AlignCenter)
        welcome_layout.addWidget(emblem)
        welcome_title = QLabel("A thoughtful workspace for your ideas")
        welcome_title.setObjectName("welcomeTitle")
        welcome_title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        welcome_layout.addWidget(welcome_title)
        welcome_subtitle = QLabel(
            "Chat with a model running on your computer. Start with a prompt, "
            "or switch to Documents, Models, or 3D Studio."
        )
        welcome_subtitle.setObjectName("welcomeSubtitle")
        welcome_subtitle.setWordWrap(True)
        welcome_subtitle.setAlignment(Qt.AlignmentFlag.AlignCenter)
        welcome_layout.addWidget(welcome_subtitle)
        suggestions = QGridLayout()
        suggestions.setHorizontalSpacing(10)
        suggestions.setVerticalSpacing(10)
        prompt_cards = (
            ("Explain a topic", "Explain a difficult topic step by step, with a simple example."),
            ("Draft or revise", "Help me draft and improve this text:"),
            ("Analyze a document", "Summarize the attached document and identify its key points."),
            ("Write code", "Help me design and write code for this task:"),
        )
        for index, (title, prompt) in enumerate(prompt_cards):
            button = QPushButton(f"{title}\n›")
            button.setObjectName("promptCard")
            button.setMinimumHeight(68)
            button.setToolTip(prompt)
            button.clicked.connect(
                lambda _checked=False, value=prompt: self._use_prompt_suggestion(value)
            )
            suggestions.addWidget(button, index // 2, index % 2)
        welcome_layout.addLayout(suggestions)
        welcome_layout.addStretch(2)
        layout.addWidget(self.welcome_panel, 1)

        self.transcript.setObjectName("chatTranscript")
        layout.addWidget(self.transcript, 1)

        composer_card = QFrame()
        composer_card.setObjectName("composerCard")
        composer_layout = QVBoxLayout(composer_card)
        composer_layout.setContentsMargins(12, 10, 12, 10)
        composer_layout.setSpacing(8)
        self.composer.setObjectName("messageComposer")
        composer_layout.addWidget(self.composer)
        composer_actions = QHBoxLayout()
        self.document_label.setObjectName("documentStatus")
        composer_actions.addWidget(self.document_label, 1)
        self.attach_button.setText("＋ Attach")
        composer_actions.addWidget(self.attach_button)
        self.cancel_button.setText("Stop")
        composer_actions.addWidget(self.cancel_button)
        self.send_button.setObjectName("primaryAction")
        self.send_button.setText("Send  ↑")
        composer_actions.addWidget(self.send_button)
        composer_layout.addLayout(composer_actions)
        layout.addWidget(composer_card)
        self.status.setObjectName("chatStatus")
        layout.addWidget(self.status)
        return page

    def _create_inspector(self) -> QWidget:
        inspector = QFrame()
        inspector.setObjectName("conversationInspector")
        inspector.setMinimumWidth(255)
        inspector.setMaximumWidth(330)
        layout = QVBoxLayout(inspector)
        layout.setContentsMargins(18, 22, 18, 18)
        layout.setSpacing(10)

        heading = QLabel("CONVERSATION")
        heading.setObjectName("sidebarTagline")
        layout.addWidget(heading)
        self.inspector_title = QLabel("New conversation")
        self.inspector_title.setObjectName("inspectorTitle")
        self.inspector_title.setWordWrap(True)
        layout.addWidget(self.inspector_title)
        self.inspector_meta = QLabel("No messages yet")
        self.inspector_meta.setObjectName("inspectorMeta")
        layout.addWidget(self.inspector_meta)
        self.inspector_state = QLabel("Ready · local model")
        self.inspector_state.setObjectName("inspectorState")
        layout.addWidget(self.inspector_state)

        actions_title = QLabel("QUICK ACTIONS")
        actions_title.setObjectName("sidebarTagline")
        layout.addSpacing(12)
        layout.addWidget(actions_title)
        actions = QGridLayout()
        actions.setSpacing(7)
        for button, text in (
            (self.rename_button, "Rename"),
            (self.export_button, "Export"),
            (self.copy_button, "Copy"),
            (self.delete_button, "Delete"),
        ):
            button.setText(text)
            button.setMinimumHeight(36)
            actions.addWidget(button, actions.count() // 2, actions.count() % 2)
        self.clear_history_button.setText("Clear all history")
        actions.addWidget(self.clear_history_button, 2, 0, 1, 2)
        layout.addLayout(actions)

        appearance_heading = QLabel("APPEARANCE")
        appearance_heading.setObjectName("sidebarTagline")
        layout.addSpacing(18)
        layout.addWidget(appearance_heading)
        theme_row = QHBoxLayout()
        theme_row.addWidget(QLabel("Color theme"))
        theme_row.addWidget(self.theme_button, 1)
        layout.addLayout(theme_row)
        accent_row = QHBoxLayout()
        accent_row.addWidget(QLabel("Accent"))
        self.accent_combo = QComboBox()
        for name, color in (
            ("Violet", "violet"),
            ("Blue", "blue"),
            ("Cyan", "cyan"),
            ("Green", "green"),
            ("Rose", "rose"),
        ):
            self.accent_combo.addItem(name, color)
        accent = str(self.settings.value("appearance/pro_accent", "violet"))
        accent_index = self.accent_combo.findData(accent)
        self.accent_combo.setCurrentIndex(max(0, accent_index))
        self.accent_combo.currentIndexChanged.connect(self._appearance_changed)
        accent_row.addWidget(self.accent_combo, 1)
        layout.addLayout(accent_row)
        font_row = QHBoxLayout()
        font_row.addWidget(QLabel("Text size"))
        self.font_size_combo = QComboBox()
        for size in (10, 11, 12, 13, 14, 16):
            self.font_size_combo.addItem(f"{size} pt", size)
        saved_font_size = int(self.settings.value("appearance/pro_font_size", 11))
        font_index = self.font_size_combo.findData(saved_font_size)
        self.font_size_combo.setCurrentIndex(max(0, font_index))
        self.font_size_combo.currentIndexChanged.connect(self._appearance_changed)
        font_row.addWidget(self.font_size_combo, 1)
        layout.addLayout(font_row)
        self.compact_mode = QCheckBox("Compact spacing")
        self.compact_mode.setChecked(
            self.settings.value("appearance/pro_compact", False, type=bool)
        )
        self.compact_mode.toggled.connect(self._appearance_changed)
        layout.addWidget(self.compact_mode)

        privacy_heading = QLabel("PRIVACY & SECURITY")
        privacy_heading.setObjectName("sidebarTagline")
        layout.addSpacing(18)
        layout.addWidget(privacy_heading)
        privacy_card = QFrame()
        privacy_card.setObjectName("privacyCard")
        privacy_layout = QVBoxLayout(privacy_card)
        privacy_layout.setContentsMargins(12, 12, 12, 12)
        privacy_layout.setSpacing(7)
        self.privacy_connection = QLabel("Connection\nOllama · loopback")
        self.privacy_connection.setObjectName("privacyStatus")
        self.privacy_connection.setWordWrap(True)
        privacy_layout.addWidget(self.privacy_connection)
        self.privacy_storage = QLabel("History\nStored locally · plaintext")
        self.privacy_storage.setObjectName("privacyStatus")
        self.privacy_storage.setWordWrap(True)
        privacy_layout.addWidget(self.privacy_storage)
        self.privacy_lock = QLabel("App lock\nNot available in this preview")
        self.privacy_lock.setObjectName("privacyStatus")
        self.privacy_lock.setWordWrap(True)
        privacy_layout.addWidget(self.privacy_lock)
        layout.addWidget(privacy_card)
        layout.addWidget(self.about_button)
        layout.addStretch(1)
        return inspector

    def _create_application_menus(self) -> None:
        file_menu = self.menuBar().addMenu("&File")
        new_action = QAction("New conversation", self)
        new_action.setShortcut("Ctrl+N")
        new_action.triggered.connect(self._new_chat)
        file_menu.addAction(new_action)
        file_menu.addSeparator()
        exit_action = QAction("Exit", self)
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)

        conversation_menu = self.menuBar().addMenu("&Conversation")
        for label, callback in (
            ("Rename", self._rename_chat),
            ("Export JSON", self._export_chat),
            ("Clear all history", self._clear_history),
        ):
            action = QAction(label, self)
            action.triggered.connect(callback)
            conversation_menu.addAction(action)

        tools_menu = self.menuBar().addMenu("&Tools")
        for label, index in (
            ("Chat", 0),
            ("Document workflows", 1),
            ("Model management", 2),
            ("3D Studio", 3),
        ):
            action = QAction(label, self)
            action.triggered.connect(
                lambda _checked=False, page_index=index: self._show_workspace_page(page_index)
            )
            tools_menu.addAction(action)

        settings_menu = self.menuBar().addMenu("&Settings")
        theme_action = QAction("Toggle color theme", self)
        theme_action.triggered.connect(self._toggle_theme)
        settings_menu.addAction(theme_action)
        help_menu = self.menuBar().addMenu("&Help")
        about_action = QAction("About & privacy", self)
        about_action.triggered.connect(self._show_about)
        help_menu.addAction(about_action)

    def _use_prompt_suggestion(self, prompt: str) -> None:
        self.composer.setPlainText(prompt)
        self.composer.setFocus()

    def _recent_chat_selected(
        self, current: QListWidgetItem | None, _previous: QListWidgetItem | None
    ) -> None:
        if current is None:
            return
        chat_id = current.data(Qt.ItemDataRole.UserRole)
        index = self.history.findData(chat_id)
        if index >= 0 and index != self.history.currentIndex():
            self.history.setCurrentIndex(index)

    def _refresh_recent_chats(self, select_id: str | None = None) -> None:
        if not hasattr(self, "recent_chats"):
            return
        current_id = select_id or self.history.currentData()
        self.recent_chats.blockSignals(True)
        self.recent_chats.clear()
        for chat_id, title in self.store.list_chats(self.history_search.text()):
            item = QListWidgetItem(title or "New conversation")
            item.setData(Qt.ItemDataRole.UserRole, chat_id)
            item.setToolTip(title or "New conversation")
            self.recent_chats.addItem(item)
            if chat_id == current_id:
                self.recent_chats.setCurrentItem(item)
        self.recent_chats.blockSignals(False)

    def _sync_chat_surface(self) -> None:
        if not hasattr(self, "welcome_panel"):
            return
        has_messages = bool(self.messages)
        self.welcome_panel.setVisible(not has_messages)
        self.transcript.setVisible(has_messages)
        self.inspector_meta.setText(
            f"{len(self.messages)} message(s)" if has_messages else "No messages yet"
        )
        self.inspector_state.setText(
            "Generating response…" if self.streaming else "Ready · local model"
        )
        record = self.store.load(self.chat_id)
        title = str(record["title"]) if record else "New conversation"
        self.inspector_title.setText(title)
        self.copy_button.setEnabled(has_messages and not self.streaming)
        FreeWindow._update_history_actions(self)

    def _refresh_history(self, select_id: str | None = None) -> None:
        super()._refresh_history(select_id)
        if hasattr(self, "recent_chats"):
            self._refresh_recent_chats(select_id)
            self._sync_chat_surface()

    def _update_history_actions(self) -> None:
        super()._update_history_actions()
        if hasattr(self, "inspector_title"):
            has_messages = bool(self.messages)
            self.inspector_meta.setText(
                f"{len(self.messages)} message(s)" if has_messages else "No messages yet"
            )
            self.inspector_state.setText(
                "Generating response…" if self.streaming else "Ready · local model"
            )
            self.copy_button.setEnabled(has_messages and not self.streaming)
            record = self.store.load(self.chat_id)
            self.inspector_title.setText(
                str(record["title"]) if record else "New conversation"
            )

    def _load_chat(self, index: int) -> None:
        super()._load_chat(index)
        if hasattr(self, "welcome_panel"):
            self._sync_chat_surface()

    def _new_chat(self) -> None:
        super()._new_chat()
        if hasattr(self, "recent_chats"):
            self.recent_chats.clearSelection()
            self._sync_chat_surface()

    def _render_messages(self) -> None:
        super()._render_messages()
        if hasattr(self, "welcome_panel"):
            self._sync_chat_surface()

    def _appearance_changed(self, _value: object = None) -> None:
        if not hasattr(self, "accent_combo"):
            return
        self.settings.setValue(
            "appearance/pro_accent", self.accent_combo.currentData()
        )
        self.settings.setValue(
            "appearance/pro_font_size", self.font_size_combo.currentData()
        )
        self.settings.setValue("appearance/pro_compact", self.compact_mode.isChecked())
        self.settings.sync()
        self._apply_professional_theme()

    def _create_3d_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(28, 24, 28, 24)
        layout.setSpacing(16)
        title = QLabel("3D Scene Studio")
        title.setObjectName("pageTitle")
        subtitle = QLabel(
            "Explore a live, orbitable 3D preview, then ask your local model for "
            "Three.js scene code."
        )
        subtitle.setObjectName("pageSubtitle")
        layout.addWidget(title)
        layout.addWidget(subtitle)

        controls = QHBoxLayout()
        controls.addWidget(QLabel("Preview object"))
        self.scene_shape = QComboBox()
        self.scene_shape.addItems(["Cube", "Sphere", "Torus"])
        controls.addWidget(self.scene_shape)
        controls.addSpacing(12)
        self.scene_spin = QCheckBox("Auto rotate")
        controls.addWidget(self.scene_spin)
        reset = QPushButton("Reset view")
        controls.addWidget(reset)
        controls.addStretch(1)
        self.ask_scene_button = QPushButton("✦  Ask AI to build this scene")
        self.ask_scene_button.setObjectName("primaryAction")
        controls.addWidget(self.ask_scene_button)
        layout.addLayout(controls)

        self.scene_view = Scene3DWidget()
        self.scene_shape.currentTextChanged.connect(self.scene_view.set_shape)
        self.scene_spin.toggled.connect(self.scene_view.set_spinning)
        reset.clicked.connect(self.scene_view.reset_camera)
        self.ask_scene_button.clicked.connect(self._ask_about_scene)
        self.scene_view.setObjectName("scene3d")
        layout.addWidget(self.scene_view, 1)
        note = QLabel(
            "This interactive preview is rendered locally. The AI action asks "
            "your selected Ollama model for Three.js code; it does not execute "
            "generated code or automatically modify a project."
        )
        note.setWordWrap(True)
        note.setObjectName("pageSubtitle")
        layout.addWidget(note)
        return page

    def _show_workspace_page(self, index: int) -> None:
        self.workspace_pages.setCurrentIndex(index)
        self.chat_nav.setChecked(index == 0)
        self.documents_nav.setChecked(index == 1)
        self.models_nav.setChecked(index == 2)
        self.productivity_nav.setChecked(index == 3)

    def _create_documents_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(28, 24, 28, 24)
        layout.setSpacing(16)
        title = QLabel("Document Workflows")
        title.setObjectName("pageTitle")
        subtitle = QLabel(
            "Review a local document, then choose whether its extracted text "
            "should accompany your next prompt."
        )
        subtitle.setWordWrap(True)
        subtitle.setObjectName("pageSubtitle")
        layout.addWidget(title)
        layout.addWidget(subtitle)

        card = QFrame()
        card.setObjectName("infoCard")
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(22, 20, 22, 20)
        card_layout.setSpacing(12)
        card_heading = QLabel("Local document context")
        card_heading.setObjectName("cardTitle")
        card_layout.addWidget(card_heading)
        self.document_workflow_status = QLabel("No document selected")
        self.document_workflow_status.setObjectName("pageSubtitle")
        card_layout.addWidget(self.document_workflow_status)
        file_types = QLabel("TXT · Markdown · CSV · PDF · Word · Excel")
        file_types.setObjectName("fileTypes")
        card_layout.addWidget(file_types)
        limits = QLabel(
            "Limits: 1.5 MB per file, up to 24,000 extracted characters, and "
            "bounded PDF/Office processing. Files are previewed before attachment."
        )
        limits.setWordWrap(True)
        limits.setObjectName("pageSubtitle")
        card_layout.addWidget(limits)
        controls = QHBoxLayout()
        self.select_document_button = QPushButton("Choose a document")
        self.select_document_button.setObjectName("primaryAction")
        self.select_document_button.clicked.connect(self._attach_document)
        controls.addWidget(self.select_document_button)
        self.remove_document_button = QPushButton("Remove attached context")
        self.remove_document_button.clicked.connect(self._remove_document_context)
        controls.addWidget(self.remove_document_button)
        controls.addStretch(1)
        card_layout.addLayout(controls)
        layout.addWidget(card)

        privacy = QLabel(
            "Privacy: files are read locally. Nothing is sent just by selecting a "
            "file. If you confirm attachment, its bounded text is sent to the "
            "local Ollama server only when you submit a chat prompt."
        )
        privacy.setWordWrap(True)
        privacy.setObjectName("privacyCallout")
        layout.addWidget(privacy)
        layout.addStretch(1)
        return page

    def _create_models_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(28, 24, 28, 24)
        layout.setSpacing(15)
        title = QLabel("Model Management")
        title.setObjectName("pageTitle")
        subtitle = QLabel(
            "Installed models are read from your local Ollama server. Pulling a "
            "model uses Ollama's configured registry and storage."
        )
        subtitle.setWordWrap(True)
        subtitle.setObjectName("pageSubtitle")
        layout.addWidget(title)
        layout.addWidget(subtitle)

        memory = detect_total_memory_bytes()
        memory_text = (
            f"{memory / 1024**3:.1f} GB detected"
            if memory
            else "Could not detect system memory"
        )
        self.hardware_summary = QLabel(
            f"Hardware guidance · {memory_text}. Model-file size is only a rough "
            "indicator of runtime memory; quantization and context length also matter. "
            "CPU/iGPU inference can be slower. Keep free disk space near the model "
            "download size, plus temporary headroom."
        )
        self.hardware_summary.setWordWrap(True)
        self.hardware_summary.setObjectName("privacyCallout")
        layout.addWidget(self.hardware_summary)

        inventory_header = QHBoxLayout()
        inventory_header.addWidget(QLabel("Installed on this Ollama server"))
        self.model_count_label = QLabel("Checking…")
        self.model_count_label.setObjectName("pageSubtitle")
        inventory_header.addWidget(self.model_count_label)
        inventory_header.addStretch(1)
        self.models_refresh_button = QPushButton("Refresh models")
        self.models_refresh_button.clicked.connect(self.client.load_models)
        inventory_header.addWidget(self.models_refresh_button)
        layout.addLayout(inventory_header)
        self.installed_models = QListWidget()
        self.installed_models.setObjectName("installedModels")
        self.installed_models.setMinimumHeight(190)
        self.installed_models.currentRowChanged.connect(self._show_model_guidance)
        layout.addWidget(self.installed_models, 1)
        self.model_guidance = QLabel(
            "Select a model to view its reported size and a cautious memory estimate."
        )
        self.model_guidance.setWordWrap(True)
        self.model_guidance.setObjectName("pageSubtitle")
        layout.addWidget(self.model_guidance)

        pull_card = QFrame()
        pull_card.setObjectName("infoCard")
        pull_layout = QVBoxLayout(pull_card)
        pull_layout.setContentsMargins(18, 16, 18, 16)
        pull_layout.addWidget(QLabel("Download a model through Ollama"))
        pull_row = QHBoxLayout()
        self.model_tag_input = QLineEdit()
        self.model_tag_input.setPlaceholderText("For example, qwen2.5:1.5b")
        self.model_tag_input.setAccessibleName("Ollama model tag to download")
        pull_row.addWidget(self.model_tag_input, 1)
        self.model_pull_action = QPushButton("Download model")
        self.model_pull_action.setObjectName("primaryAction")
        self.model_pull_action.clicked.connect(self._pull_model_from_manager)
        pull_row.addWidget(self.model_pull_action)
        self.model_cancel_action = QPushButton("Cancel")
        self.model_cancel_action.setEnabled(False)
        self.model_cancel_action.clicked.connect(self._cancel_model_download)
        pull_row.addWidget(self.model_cancel_action)
        pull_layout.addLayout(pull_row)
        self.model_progress = QProgressBar()
        self.model_progress.setRange(0, 0)
        self.model_progress.setVisible(False)
        pull_layout.addWidget(self.model_progress)
        self.model_progress_label = QLabel("Ready")
        self.model_progress_label.setWordWrap(True)
        self.model_progress_label.setObjectName("pageSubtitle")
        pull_layout.addWidget(self.model_progress_label)
        layout.addWidget(pull_card)

        self.model_storage_note = QLabel(
            "Custom storage: Ollama manages its model directory. If the Ollama "
            "server is started with OLLAMA_MODELS set (for example "
            "D:\\Xai Workspace\\LLMs Models), this list reflects models exposed "
            "by that server. Zirak AI does not scan or change model files."
        )
        self.model_storage_note.setWordWrap(True)
        self.model_storage_note.setObjectName("pageSubtitle")
        layout.addWidget(self.model_storage_note)
        return page

    def _models_loaded(self, model_names: list[str]) -> None:
        super()._models_loaded(model_names)
        self._set_connection_status("online", "●  OLLAMA ONLINE")
        self.model_count_label.setText(f"{len(model_names)} model(s)")
        if not model_names:
            self._set_connection_status("online", "●  OLLAMA ONLINE · NO MODELS")

    def _request_failed(self, message: str) -> None:
        super()._request_failed(message)
        if hasattr(self, "connection_badge"):
            self._set_connection_status("offline", "●  OLLAMA UNAVAILABLE")
        if hasattr(self, "model_progress_label"):
            self.model_progress_label.setText(message)

    def _set_connection_status(self, state: str, text: str) -> None:
        self.connection_badge.setText(text)
        self.connection_badge.setProperty("connectionState", state)
        self.connection_badge.style().unpolish(self.connection_badge)
        self.connection_badge.style().polish(self.connection_badge)

    def _model_details_loaded(self, models: list[dict]) -> None:
        self._model_details = models
        self._refresh_model_inventory()

    def _refresh_model_inventory(self) -> None:
        if not hasattr(self, "installed_models"):
            return
        self.installed_models.clear()
        self._model_details = getattr(self, "_model_details", [])
        if not self._model_details:
            self.installed_models.addItem("No models reported yet. Refresh Ollama.")
            self.installed_models.item(0).setFlags(Qt.ItemFlag.NoItemFlags)
            return
        for model in self._model_details:
            size = model.get("size")
            item_text = f"{model['name']}  ·  {format_model_size(size)}"
            self.installed_models.addItem(item_text)
            self.installed_models.item(self.installed_models.count() - 1).setData(
                Qt.ItemDataRole.UserRole, model
            )
        self.installed_models.setCurrentRow(0)

    def _show_model_guidance(self, row: int) -> None:
        if row < 0:
            return
        item = self.installed_models.item(row)
        model = item.data(Qt.ItemDataRole.UserRole)
        if not isinstance(model, dict):
            return
        size = model.get("size")
        self.model_guidance.setText(
            f"{model['name']} · {format_model_size(size)}. "
            f"{model_hardware_guidance(size, detect_total_memory_bytes())}"
        )

    def _pull_model_from_manager(self) -> None:
        from shared_core.ollama_models import validate_ollama_model_name

        if self.streaming:
            self.model_progress_label.setText(
                "Wait for the current response before downloading a model."
            )
            return
        if self.model_pull_worker and self.model_pull_worker.isRunning():
            self.model_progress_label.setText("A model download is already running.")
            return
        try:
            model_name = validate_ollama_model_name(self.model_tag_input.text())
        except ValueError as error:
            QMessageBox.warning(self, "Invalid model tag", str(error))
            return
        self.model_progress.setVisible(True)
        self.model_progress_label.setText(f"Preparing to download {model_name}…")
        self.model_pull_action.setEnabled(False)
        self.model_cancel_action.setEnabled(True)
        self._start_model_download(model_name)

    def _model_download_progress(self, message: str) -> None:
        super()._model_download_progress(message)
        if hasattr(self, "model_progress_label"):
            self.model_progress_label.setText(message)
            percent_text = message.rsplit(" · ", 1)[-1].removesuffix("%")
            if percent_text.isdigit():
                self.model_progress.setRange(0, 100)
                self.model_progress.setValue(int(percent_text))
            else:
                self.model_progress.setRange(0, 0)

    def _cancel_model_download(self) -> None:
        super()._cancel_model_download()
        if hasattr(self, "model_progress_label") and self.model_pull_worker:
            self.model_progress_label.setText("Stopping model download…")

    def _model_download_failed(self, message: str) -> None:
        super()._model_download_failed(message)
        if hasattr(self, "model_progress_label"):
            self.model_progress_label.setText(f"Download failed: {message}")

    def _model_download_finished(self) -> None:
        super()._model_download_finished()
        if hasattr(self, "model_progress"):
            self.model_progress.setVisible(False)
            self.model_pull_action.setEnabled(True)
            self.model_cancel_action.setEnabled(False)
            if self.model_progress_label.text().startswith("Stopping"):
                self.model_progress_label.setText("Download cancelled.")

    def _attach_document(self) -> None:
        super()._attach_document()
        self._sync_document_workflow()

    def _remove_document_context(self) -> None:
        if self.streaming:
            self.status.setText("Wait for the current response before changing documents.")
            return
        self.pending_document = ""
        self.document_label.setText("No local text document attached")
        self._sync_document_workflow()

    def _sync_document_workflow(self) -> None:
        if not hasattr(self, "document_workflow_status"):
            return
        self.document_workflow_status.setText(
            self.document_label.text()
        )

    def _finished(self) -> None:
        super()._finished()
        self._sync_document_workflow()

    def _ask_about_scene(self) -> None:
        shape = self.scene_view.shape
        self.code_role.setCurrentIndex(self.code_role.findData("three_d"))
        self.composer.setPlainText(
            f"Create a polished, interactive Three.js {shape.lower()} scene inspired "
            "by the 3D Scene Studio preview. Provide a complete self-contained "
            "HTML example with responsive layout, orbit controls, lighting, and "
            "clear instructions to run it. Do not claim that you executed it."
        )
        self._show_workspace_page(0)
        self.composer.setFocus()

    def _build_request_content(self, prompt: str) -> str:
        base = super()._build_request_content(prompt)
        return prompt_with_code_role(
            base, str(self.code_role.currentData() or "logic")
        )

    def _apply_professional_theme(self) -> None:
        accents = {
            "violet": ("#a58bff", "#6654d9"),
            "blue": ("#75a9ff", "#356bd6"),
            "cyan": ("#59d5e8", "#16869a"),
            "green": ("#63d6a5", "#148568"),
            "rose": ("#ff91b2", "#c34472"),
        }
        accent_pair = accents.get(str(self.settings.value("appearance/pro_accent", "violet")))
        accent = accent_pair[0 if self.dark else 1]
        font_size = int(self.settings.value("appearance/pro_font_size", 11))
        compact = self.settings.value("appearance/pro_compact", False, type=bool)
        padding = "6px 10px" if compact else "9px 13px"
        if self.dark:
            page, sidebar, panel, field = "#0b1020", "#101827", "#121c30", "#0d1525"
            border, text, muted = "#29364c", "#f3f7ff", "#9baac3"
            active, hover, success = "#1c2a43", "#18263c", "#69e1c2"
        else:
            page, sidebar, panel, field = "#f5f7fb", "#edf1f8", "#ffffff", "#ffffff"
            border, text, muted = "#d5deeb", "#17243a", "#5a6b83"
            active, hover, success = "#e3e9f8", "#edf2fa", "#148568"
        self.setStyleSheet(
            f"QMainWindow,QWidget{{background:{page};color:{text};font-family:'Segoe UI';"
            f"font-size:{font_size}pt;}}"
            "QLabel{background:transparent;}"
            f"QFrame#workspaceSidebar,QFrame#conversationInspector{{background:{sidebar};}}"
            f"QFrame#workspaceSidebar{{border-right:1px solid {border};}}"
            f"QFrame#conversationInspector{{border-left:1px solid {border};}}"
            f"QLabel#sidebarBrand{{font-size:19pt;font-weight:700;color:{text};}}"
            f"QLabel#sidebarTagline,QLabel#toolbarLabel{{font-size:9pt;font-weight:700;"
            f"letter-spacing:1px;color:{muted};}}"
            f"QLabel#sidebarHelp,QLabel#pageSubtitle,QLabel#inspectorMeta,"
            f"QLabel#inspectorState,QLabel#documentStatus,QLabel#chatStatus,"
            f"QLabel#privacyStatus{{color:{muted};}}"
            f"QLabel#localBadge,QLabel#localModeNote{{color:{success};font-weight:700;}}"
            f"QLabel#localBadge[connectionState=\"offline\"]{{color:{'#bd3449' if not self.dark else '#ff8291'};}}"
            f"QLabel#localBadge[connectionState=\"checking\"]{{color:{'#9a7415' if not self.dark else '#ffd18b'};}}"
            f"QLabel#pageTitle{{font-size:26pt;font-weight:700;color:{text};}}"
            f"QLabel#cardTitle,QLabel#inspectorTitle{{font-size:15pt;font-weight:700;color:{text};}}"
            f"QLabel#welcomeEmblem{{color:{accent};font-size:34pt;font-weight:700;}}"
            f"QLabel#welcomeTitle{{font-size:23pt;font-weight:700;color:{text};}}"
            f"QLabel#welcomeSubtitle{{color:{muted};font-size:12pt;}}"
            f"QLabel#fileTypes{{color:{accent};font-weight:700;}}"
            f"QLabel#privacyCallout{{background:{panel};border:1px solid {border};"
            f"border-radius:12px;padding:14px;color:{muted};}}"
            f"QFrame#infoCard,QFrame#privacyCard,QFrame#composerCard{{background:{panel};"
            f"border:1px solid {border};border-radius:14px;}}"
            f"QWidget#chatWorkspace{{background:{page};}}"
            f"QWidget#welcomePanel{{background:transparent;}}"
            f"QPushButton{{background:{panel};border:1px solid {border};border-radius:9px;"
            f"padding:{padding};color:{text};}}"
            f"QPushButton:hover{{background:{hover};border-color:{accent};}}"
            f"QPushButton:checked,QPushButton#primaryAction,QPushButton#newConversationButton{{"
            f"background:{accent};border-color:{accent};color:{'#10111b' if self.dark else '#ffffff'};"
            f"font-weight:600;}}"
            f"QPushButton#workspaceNav{{text-align:left;background:transparent;border-color:transparent;}}"
            f"QPushButton#workspaceNav:checked{{background:{active};color:{accent};}}"
            f"QPushButton#promptCard{{text-align:left;background:{panel};font-weight:600;}}"
            f"QPushButton:disabled{{color:{muted};background:{field};}}"
            f"QLineEdit,QComboBox,QPlainTextEdit,QListWidget{{background:{field};"
            f"border:1px solid {border};border-radius:9px;padding:8px;color:{text};"
            f"selection-background-color:{accent};}}"
            f"QPlainTextEdit{{padding:12px;}}"
            f"QPlainTextEdit#chatTranscript{{border:0;background:transparent;}}"
            f"QPlainTextEdit#messageComposer{{border:0;background:transparent;"
            f"min-height:{54 if compact else 70}px;}}"
            f"QListWidget::item{{padding:{'7px' if compact else '10px'};border-radius:7px;}}"
            f"QListWidget::item:selected{{background:{active};}}"
            f"QCheckBox{{spacing:8px;color:{text};}}"
            f"QCheckBox::indicator{{width:16px;height:16px;}}"
            f"QProgressBar{{background:{field};border:1px solid {border};border-radius:6px;"
            "height:12px;text-align:center;}"
            f"QProgressBar::chunk{{background:{accent};border-radius:5px;}}"
            f"QWidget#scene3d{{border:1px solid {border};border-radius:15px;}}"
            f"QMenuBar,QMenu{{background:{sidebar};color:{text};}}"
            f"QMenu::item:selected{{background:{active};}}"
            f"QSplitter::handle{{background:{border};width:1px;}}"
        )
        self.theme_button.setText("Light theme" if self.dark else "Dark theme")

    def _apply_theme(self) -> None:
        self._apply_professional_theme()

    def _document_filter(self) -> str:
        return (
            "Supported documents (*.txt *.md *.csv *.pdf *.docx *.xlsx);;"
            "Text and CSV (*.txt *.md *.csv);;PDF files (*.pdf);;"
            "Word documents (*.docx);;Excel workbooks (*.xlsx)"
        )

    def _extract_document_context(self, document: Path) -> str:
        self.policy.require(Feature.ADVANCED_DOCUMENTS)
        return extract_document_text(document)

    def _show_about(self) -> None:
        QMessageBox.information(
            self,
            "About Zirak AI Professional",
            "Zirak AI Professional 2.0.0 · Engineering preview\n\n"
            "This local test build includes Chat, Document Workflows, Model "
            "Management, and Productivity workspaces; local 3D previews; coding "
            "task profiles; model-size guidance; and bounded "
            "TXT/MD/CSV/PDF/DOCX/XLSX context extraction.\n\n"
            "The model manager reads model names/sizes from local Ollama and "
            "uses system memory only for on-device guidance. Model downloads "
            "contact Ollama's configured registry.\n\n"
            "Prompts and selected document excerpts are sent to Ollama at "
            "127.0.0.1:11434. Conversations are stored unencrypted at "
            f"{self.store.path}. Do not use this preview for sensitive data.\n\n"
            "This is not a paid entitlement, signed release, or security-certified product.",
        )


def run() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("Zirak AI Professional")
    app.setOrganizationName("Zirak AI Professional")
    app.setApplicationDisplayName("Zirak AI Professional")
    try:
        window = ProfessionalWindow()
    except (OSError, sqlite3.Error) as error:
        QMessageBox.critical(
            None,
            "Zirak AI Professional could not start",
            str(error),
        )
        return 1
    window.show()
    show_first_launch_welcome(window)
    return app.exec()
