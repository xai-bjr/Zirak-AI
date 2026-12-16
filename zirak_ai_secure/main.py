import sys
import sqlite3
import time

from PySide6.QtCore import QEvent, QObject, QLockFile, Qt, QTimer
from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QDialog,
    QFormLayout,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QScrollArea,
    QPlainTextEdit,
    QPushButton,
    QStackedWidget,
    QFrame,
    QVBoxLayout,
    QWidget,
)

from shared_core.launch_notice import show_first_launch_welcome
from shared_core.ollama_models import validate_ollama_model_name

from .auth import AuthService, AuthenticationError, Session
from .crypto import CryptoError
from .ollama import SecureOllamaClient
from .storage import SecureStore, SecureStoreError, default_data_directory


class SetupDialog(QDialog):
    def __init__(self, auth: AuthService) -> None:
        super().__init__()
        self.auth = auth
        self.setWindowTitle("Create Secure Edition administrator")
        self.setMinimumWidth(420)
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel("Create the first local administrator account."))
        form = QFormLayout()
        self.username = QLineEdit()
        self.password = QLineEdit()
        self.password.setEchoMode(QLineEdit.EchoMode.Password)
        self.confirm = QLineEdit()
        self.confirm.setEchoMode(QLineEdit.EchoMode.Password)
        form.addRow("User name", self.username)
        form.addRow("Password", self.password)
        form.addRow("Confirm password", self.confirm)
        layout.addLayout(form)
        layout.addWidget(QLabel(
            "Use 12+ characters and at least three character types. "
            "There is no password-recovery backdoor."
        ))
        self.error = QLabel()
        self.error.setStyleSheet("color: #c62828")
        layout.addWidget(self.error)
        button = QPushButton("Create administrator")
        button.clicked.connect(self._create)
        layout.addWidget(button)

    def _create(self) -> None:
        if self.password.text() != self.confirm.text():
            self.error.setText("The passwords do not match.")
            return
        try:
            self.auth.create_initial_admin(self.username.text(), self.password.text())
        except (AuthenticationError, SecureStoreError, sqlite3.Error) as error:
            self.error.setText(str(error))
            return
        self.accept()


class LoginDialog(QDialog):
    def __init__(self, auth: AuthService) -> None:
        super().__init__()
        self.auth = auth
        self.session: Session | None = None
        self.setWindowTitle("Sign in to Zirak AI Secure")
        self.setMinimumWidth(360)
        layout = QVBoxLayout(self)
        form = QFormLayout()
        self.username = QLineEdit()
        self.password = QLineEdit()
        self.password.setEchoMode(QLineEdit.EchoMode.Password)
        form.addRow("User name", self.username)
        form.addRow("Password", self.password)
        layout.addLayout(form)
        self.error = QLabel()
        self.error.setStyleSheet("color: #c62828")
        layout.addWidget(self.error)
        button = QPushButton("Sign in")
        button.clicked.connect(self._login)
        layout.addWidget(button)
        self.password.returnPressed.connect(self._login)

    def _login(self) -> None:
        try:
            self.session = self.auth.authenticate(
                self.username.text(), self.password.text()
            )
        except AuthenticationError as error:
            self.error.setText(str(error))
            self.password.clear()
            return
        self.accept()


class CreateUserDialog(QDialog):
    def __init__(self, auth: AuthService, session: Session) -> None:
        super().__init__()
        self.auth = auth
        self.session = session
        self.setWindowTitle("Create local account")
        self.setMinimumWidth(380)
        layout = QVBoxLayout(self)
        form = QFormLayout()
        self.username = QLineEdit()
        self.password = QLineEdit()
        self.password.setEchoMode(QLineEdit.EchoMode.Password)
        self.role = QComboBox()
        self.role.addItem("Standard user", "standard_user")
        self.role.addItem("Read-only", "read_only")
        self.role.addItem("Administrator", "admin")
        form.addRow("User name", self.username)
        form.addRow("Password", self.password)
        form.addRow("Role", self.role)
        layout.addLayout(form)
        self.error = QLabel()
        self.error.setStyleSheet("color: #c62828")
        layout.addWidget(self.error)
        button = QPushButton("Create account")
        button.clicked.connect(self._create)
        layout.addWidget(button)

    def _create(self) -> None:
        try:
            self.auth.create_account(
                self.session, self.username.text(), self.password.text(),
                str(self.role.currentData()),
            )
        except AuthenticationError as error:
            self.error.setText(str(error))
            return
        self.accept()


class _ActivityWatcher(QObject):
    def __init__(self, auth: AuthService, session: Session, window: "SecureMainWindow"):
        super().__init__(window)
        self.auth = auth
        self.session = session
        self.window = window

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:
        if event.type() in (QEvent.Type.KeyPress, QEvent.Type.MouseButtonPress):
            if not self.auth.touch(self.session):
                QTimer.singleShot(0, self.window.expire_session)
        return False


class SecureMainWindow(QMainWindow):
    NAVIGATION = (
        (
            "WORKSPACE",
            (
                ("new_conversation", "New Conversation"),
                ("conversation_history", "Conversation History"),
                ("documents", "Documents"),
                ("local_knowledge", "Local Knowledge"),
                ("spreadsheet_workspace", "Spreadsheet Workspace"),
            ),
        ),
        (
            "SECURITY",
            (
                ("security_dashboard", "Security Dashboard"),
                ("encryption_storage", "Encryption & Storage"),
                ("network_policies", "Network Policies"),
                ("audit_logs", "Audit Logs"),
                ("backup_recovery", "Backup & Recovery"),
            ),
        ),
        (
            "ADMINISTRATION",
            (
                ("user_management", "User Management"),
                ("system_configuration", "System Configuration"),
                ("model_management", "AI Model Management"),
                ("administrator_account", "Administrator Account"),
            ),
        ),
    )

    def __init__(self, store: SecureStore, auth: AuthService, session: Session):
        super().__init__()
        self.store = store
        self.auth = auth
        self.session = session
        self.client = SecureOllamaClient(self)
        self.chat_id = store.new_chat_id()
        self.messages: list[dict[str, str]] = []
        self._streaming = False
        self._request_error: str | None = None
        self.setWindowTitle("Zirak AI Secure")
        self.resize(1440, 900)
        self.setMinimumSize(1080, 700)
        self.nav_buttons: dict[str, QPushButton] = {}
        self.pages: dict[str, QWidget] = {}

        central = QWidget()
        root = QHBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)
        self.sidebar = self._build_sidebar()
        root.addWidget(self.sidebar)
        main_panel = QWidget()
        main_layout = QVBoxLayout(main_panel)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)
        self.page_heading = QLabel("New Conversation")
        self.page_heading.setObjectName("pageHeading")
        self.page_heading.setMinimumHeight(72)
        self.page_heading.setContentsMargins(28, 12, 24, 12)
        main_layout.addWidget(self.page_heading)
        self.page_stack = QStackedWidget()
        main_layout.addWidget(self.page_stack, 1)
        root.addWidget(main_panel, 1)
        self.setCentralWidget(central)
        self._build_pages()
        self._navigate("new_conversation")

        if session.role == "read_only":
            self.composer.setEnabled(False)
            self.send_button.setEnabled(False)
            self.composer.setPlaceholderText("This account has read-only access.")
        self.client.models_loaded.connect(self._models_loaded)
        self.client.token_received.connect(self._token_received)
        self.client.failed.connect(self._request_failed)
        self.client.finished.connect(self._request_finished)
        self.client.load_models()
        self._refresh_history()
        self._refresh_audit_summary()

        self._watcher = _ActivityWatcher(auth, session, self)
        QApplication.instance().installEventFilter(self._watcher)
        self._expiry_timer = QTimer(self)
        self._expiry_timer.timeout.connect(self._check_expiry)
        self._expiry_timer.start(15_000)

    def _build_sidebar(self) -> QFrame:
        sidebar = QFrame()
        sidebar.setObjectName("secureSidebar")
        sidebar.setFixedWidth(286)
        layout = QVBoxLayout(sidebar)
        layout.setContentsMargins(18, 22, 18, 16)
        layout.setSpacing(7)
        brand = QLabel("ZIRAK AI")
        brand.setObjectName("brand")
        layout.addWidget(brand)
        edition = QLabel("SECURE EDITION · 1.0")
        edition.setObjectName("editionLabel")
        layout.addWidget(edition)
        offline = QLabel("●  Offline")
        offline.setObjectName("offlineBadge")
        offline.setToolTip(
            "Inference is restricted to local Ollama. Model downloads are managed separately."
        )
        layout.addWidget(offline)
        layout.addSpacing(15)

        nav_scroll = QScrollArea()
        nav_scroll.setWidgetResizable(True)
        nav_scroll.setFrameShape(QFrame.Shape.NoFrame)
        nav_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        nav_content = QWidget()
        nav_layout = QVBoxLayout(nav_content)
        nav_layout.setContentsMargins(0, 0, 0, 0)
        nav_layout.setSpacing(4)
        for heading, items in self.NAVIGATION:
            section_label = QLabel(heading)
            section_label.setObjectName("navSection")
            nav_layout.addWidget(section_label)
            for page_id, label in items:
                button = QPushButton(label)
                button.setObjectName("navButton")
                button.setCheckable(True)
                button.setMinimumHeight(40)
                button.clicked.connect(
                    lambda _checked=False, target=page_id: self._request_navigation(target)
                )
                if (
                    page_id in {
                        "user_management",
                        "system_configuration",
                        "audit_logs",
                        "backup_recovery",
                    }
                    and self.session.role != "admin"
                ):
                    button.setEnabled(False)
                    button.setToolTip("Administrator access is required.")
                self.nav_buttons[page_id] = button
                nav_layout.addWidget(button)
            nav_layout.addSpacing(12)
        nav_layout.addStretch(1)
        nav_scroll.setWidget(nav_content)
        layout.addWidget(nav_scroll, 1)
        account = QLabel(f"{self.session.username}\n{self.session.role.replace('_', ' ').title()}")
        account.setObjectName("sidebarAccount")
        account.setWordWrap(True)
        layout.addWidget(account)
        return sidebar

    def _build_pages(self) -> None:
        self._build_chat_page()
        self._build_history_page()
        self._build_placeholder_page(
            "documents",
            "Documents",
            "Document ingestion and managed document storage are not included in this Secure Edition preview.",
        )
        self._build_placeholder_page(
            "local_knowledge",
            "Local Knowledge",
            "A searchable, encrypted local knowledge library is not available in this preview.",
        )
        self._build_placeholder_page(
            "spreadsheet_workspace",
            "Spreadsheet Workspace",
            "Spreadsheet generation and review are not implemented in Secure Edition yet.",
        )
        self._build_dashboard_page()
        self._build_encryption_page()
        self._build_network_page()
        self._build_audit_page()
        self._build_placeholder_page(
            "backup_recovery",
            "Backup & Recovery",
            "Verified secure backup and restore are not implemented. Do not copy only the database: "
            "encrypted records also require the matching Windows-protected master key.",
        )
        self._build_user_management_page()
        self._build_placeholder_page(
            "system_configuration",
            "System Configuration",
            "Secure network settings are fixed by policy in this preview; editable organization-wide "
            "configuration is not implemented.",
        )
        self._build_model_management_page()
        self._build_account_page()

    def _page(self, page_id: str, title: str, subtitle: str = "") -> QVBoxLayout:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(32, 24, 32, 28)
        layout.setSpacing(16)
        if subtitle:
            description = QLabel(subtitle)
            description.setObjectName("pageDescription")
            description.setWordWrap(True)
            layout.addWidget(description)
        layout.addStretch(1)
        self.pages[page_id] = page
        self.page_stack.addWidget(page)
        page.setProperty("pageTitle", title)
        return layout

    @staticmethod
    def _insert_before_stretch(layout: QVBoxLayout, widget: QWidget) -> None:
        layout.insertWidget(max(0, layout.count() - 1), widget)

    def _build_chat_page(self) -> None:
        layout = self._page(
            "new_conversation",
            "New Conversation",
            "A private assistant powered by a model running on this computer.",
        )
        privacy = QLabel(
            "Secure Edition sends prompts only to Ollama at 127.0.0.1:11434. "
            "It does not provide online search or access files on your behalf."
        )
        privacy.setObjectName("notice")
        privacy.setWordWrap(True)
        self._insert_before_stretch(layout, privacy)
        model_row = QHBoxLayout()
        model_row.addWidget(QLabel("Local model"))
        self.models = QComboBox()
        self.models.setMinimumWidth(260)
        self.models.setAccessibleName("Installed local Ollama models")
        model_row.addWidget(self.models, 1)
        refresh = QPushButton("Refresh")
        refresh.clicked.connect(self.client.load_models)
        model_row.addWidget(refresh)
        self._insert_before_stretch(layout, self._wrap_layout(model_row))
        self.transcript = QPlainTextEdit()
        self.transcript.setReadOnly(True)
        self.transcript.setPlaceholderText("Your conversation will appear here.")
        self.transcript.setMinimumHeight(180)
        self._insert_before_stretch(layout, self.transcript)
        self.composer = QPlainTextEdit()
        self.composer.setPlaceholderText("Message your local model…")
        self.composer.setFixedHeight(96)
        self._insert_before_stretch(layout, self.composer)
        controls = QHBoxLayout()
        self.status = QLabel("Connecting to local Ollama…")
        self.status.setObjectName("muted")
        self.status.setTextFormat(Qt.TextFormat.PlainText)
        controls.addWidget(self.status, 1)
        self.send_button = QPushButton("Send")
        self.send_button.setObjectName("primaryButton")
        self.send_button.clicked.connect(self._send)
        controls.addWidget(self.send_button)
        self.cancel_button = QPushButton("Cancel")
        self.cancel_button.clicked.connect(self.client.cancel)
        self.cancel_button.setEnabled(False)
        controls.addWidget(self.cancel_button)
        self._insert_before_stretch(layout, self._wrap_layout(controls))

    def _build_history_page(self) -> None:
        layout = self._page(
            "conversation_history",
            "Conversation History",
            "Your conversations are stored in the encrypted local database.",
        )
        self.history = QListWidget()
        self.history.itemDoubleClicked.connect(self._load_selected_chat)
        self._insert_before_stretch(layout, self.history)
        open_button = QPushButton("Open selected conversation")
        open_button.clicked.connect(lambda: self._load_selected_chat())
        self._insert_before_stretch(layout, open_button)

    def _build_placeholder_page(self, page_id: str, title: str, message: str) -> None:
        layout = self._page(page_id, title, "Secure Edition · Preview")
        notice = QLabel(message)
        notice.setObjectName("notice")
        notice.setWordWrap(True)
        self._insert_before_stretch(layout, notice)

    def _build_dashboard_page(self) -> None:
        layout = self._page(
            "security_dashboard",
            "Security Dashboard",
            "A live summary of the protections this installation actually provides.",
        )
        self.audit_summary = QLabel()
        self.audit_summary.setObjectName("notice")
        self.audit_summary.setWordWrap(True)
        self._insert_before_stretch(layout, self.audit_summary)
        details = QLabel(
            "• Local-only Ollama endpoint enforced by application policy\n"
            "• Conversation and account records protected with authenticated encryption\n"
            "• Master key protected for the current Windows user\n"
            "• Session expiry and role checks enabled\n"
            "• No telemetry or online provider configured by Secure Edition"
        )
        details.setObjectName("detailPanel")
        details.setWordWrap(True)
        self._insert_before_stretch(layout, details)

    def _build_encryption_page(self) -> None:
        layout = self._page(
            "encryption_storage",
            "Encryption & Storage",
            "Storage protections and their scope for this user profile.",
        )
        description = QLabel(
            "Conversation and account payloads use AES-GCM authenticated encryption. "
            "The 256-bit data key is wrapped with Windows DPAPI for the current user. "
            "Database structure and some audit metadata are not encrypted. "
            "Losing the protected key makes encrypted records unrecoverable.\n\n"
            f"Database: {self.store.path}\n"
            f"Protected key: {self.store.key_path}"
        )
        description.setObjectName("detailPanel")
        description.setWordWrap(True)
        self._insert_before_stretch(layout, description)

    def _build_network_page(self) -> None:
        layout = self._page(
            "network_policies",
            "Network Policies",
            "Secure Edition keeps model inference on the local machine.",
        )
        details = QLabel(
            "Allowed by this app: HTTP requests to http://127.0.0.1:11434 for local Ollama.\n\n"
            "Blocked by this app: remote model endpoints, online AI providers, and web-search services.\n\n"
            "Important: Secure Edition does not download models. Running an Ollama pull command "
            "outside this app can contact Ollama's model registry; that separate Ollama process "
            "is not controlled by this application's network policy."
        )
        details.setObjectName("detailPanel")
        details.setWordWrap(True)
        self._insert_before_stretch(layout, details)

    def _build_audit_page(self) -> None:
        layout = self._page(
            "audit_logs",
            "Audit Logs",
            "Recent local security events. The event chain is checked at startup.",
        )
        self.audit_list = QListWidget()
        self._insert_before_stretch(layout, self.audit_list)
        refresh = QPushButton("Refresh audit events")
        refresh.clicked.connect(self._refresh_audit_events)
        self._insert_before_stretch(layout, refresh)

    def _build_user_management_page(self) -> None:
        layout = self._page(
            "user_management",
            "User Management",
            "Local accounts and roles for this Windows installation.",
        )
        self.account_list = QListWidget()
        self._insert_before_stretch(layout, self.account_list)
        create = QPushButton("Create local account")
        create.clicked.connect(self._create_user)
        self._insert_before_stretch(layout, create)

    def _build_model_management_page(self) -> None:
        layout = self._page(
            "model_management",
            "AI Model Management",
            "Any model installed in Ollama can be selected for local inference.",
        )
        note = QLabel(
            "Secure Edition only lists models already installed in local Ollama. "
            "It does not download models or contact an online registry."
        )
        note.setObjectName("notice")
        note.setWordWrap(True)
        self._insert_before_stretch(layout, note)
        self.model_inventory = QListWidget()
        self._insert_before_stretch(layout, self.model_inventory)
        controls = QHBoxLayout()
        refresh = QPushButton("Refresh installed models")
        refresh.clicked.connect(self.client.load_models)
        controls.addWidget(refresh)
        copy_command = QPushButton("Copy Ollama download command…")
        copy_command.clicked.connect(self._copy_model_command)
        controls.addWidget(copy_command)
        self._insert_before_stretch(layout, self._wrap_layout(controls))
        self.model_status = QLabel("Connecting to local Ollama…")
        self.model_status.setObjectName("muted")
        self._insert_before_stretch(layout, self.model_status)
        command_note = QLabel(
            "The copied command is for running manually outside Secure Edition. "
            "Ollama may use the network when downloading."
        )
        command_note.setObjectName("muted")
        command_note.setWordWrap(True)
        self._insert_before_stretch(layout, command_note)

    def _build_account_page(self) -> None:
        layout = self._page(
            "administrator_account",
            "Administrator Account",
            "Signed-in identity and session controls.",
        )
        info = QLabel(
            f"User: {self.session.username}\n"
            f"Role: {self.session.role.replace('_', ' ').title()}\n"
            f"Session expires: {time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(self.session.expires_at))}"
        )
        info.setObjectName("detailPanel")
        self._insert_before_stretch(layout, info)
        change_password = QPushButton("Change password")
        change_password.clicked.connect(self._change_password)
        self._insert_before_stretch(layout, change_password)
        self.admin_button = QPushButton("Create user")
        self.admin_button.clicked.connect(self._create_user)
        self.admin_button.setVisible(self.session.role == "admin")
        self._insert_before_stretch(layout, self.admin_button)

    @staticmethod
    def _wrap_layout(layout: QHBoxLayout) -> QWidget:
        wrapper = QWidget()
        wrapper.setLayout(layout)
        return wrapper

    def _navigate(self, page_id: str) -> None:
        button = self.nav_buttons.get(page_id)
        page = self.pages.get(page_id)
        if button is None or page is None or not button.isEnabled():
            return
        self.page_stack.setCurrentWidget(page)
        self.page_heading.setText(str(page.property("pageTitle")))
        for key, nav_button in self.nav_buttons.items():
            nav_button.setChecked(key == page_id)
        if page_id == "conversation_history":
            self._refresh_history()
        elif page_id == "audit_logs":
            self._refresh_audit_events()
        elif page_id == "user_management":
            self._refresh_accounts()
        elif page_id == "model_management":
            self.client.load_models()
        elif page_id == "new_conversation":
            self.composer.setFocus()

    def _request_navigation(self, page_id: str) -> None:
        if page_id == "new_conversation":
            self._new_chat()
        else:
            self._navigate(page_id)

    def _models_loaded(self, model_names: list[str]) -> None:
        current = self.models.currentText()
        self.models.clear()
        self.models.addItems(model_names)
        self.model_inventory.clear()
        self.model_inventory.addItems(model_names)
        if not model_names:
            self.model_inventory.addItem("No models are installed in local Ollama.")
        if current:
            index = self.models.findText(current)
            if index >= 0:
                self.models.setCurrentIndex(index)
        message = (
            f"{len(model_names)} local model(s) available."
            if model_names else "No local models found. Install one in Ollama."
        )
        self.status.setText(message)
        self.model_status.setText(message)

    def _refresh_history(self, select_id: str | None = None) -> None:
        try:
            chats = self.auth.list_chats(self.session)
        except (AuthenticationError, SecureStoreError, sqlite3.Error) as error:
            QMessageBox.warning(self, "Conversation history unavailable", str(error))
            return
        self.history.blockSignals(True)
        self.history.clear()
        for chat in chats:
            item = QListWidgetItem(chat["title"] or "New conversation")
            item.setData(Qt.ItemDataRole.UserRole, chat["id"])
            self.history.addItem(item)
        if select_id:
            for index in range(self.history.count()):
                item = self.history.item(index)
                if item.data(Qt.ItemDataRole.UserRole) == select_id:
                    self.history.setCurrentItem(item)
                    break
        self.history.blockSignals(False)

    def _load_selected_chat(self, item: QListWidgetItem | None = None) -> None:
        item = item or self.history.currentItem()
        chat_id = item.data(Qt.ItemDataRole.UserRole) if item else None
        if not chat_id:
            return
        try:
            record = self.auth.load_chat(self.session, str(chat_id))
        except (AuthenticationError, SecureStoreError, sqlite3.Error) as error:
            QMessageBox.warning(self, "Conversation could not be opened", str(error))
            return
        if record is None:
            return
        self.chat_id = str(chat_id)
        self.messages = list(record["messages"])
        self._render_messages()
        self._navigate("new_conversation")

    def _new_chat(self) -> None:
        if self._streaming:
            return
        self.chat_id = self.store.new_chat_id()
        self.messages = []
        self.transcript.clear()
        self.composer.clear()
        self.history.clearSelection()
        self._navigate("new_conversation")

    def _send(self) -> None:
        prompt = self.composer.toPlainText().strip()
        if not prompt or self._streaming or self.models.currentText() == "":
            return
        self.messages.append({"role": "user", "content": prompt})
        self.messages.append({"role": "assistant", "content": ""})
        self.composer.clear()
        self._render_messages()
        self._request_error = None
        title = next(
            (item["content"][:60] for item in self.messages if item["role"] == "user"),
            "New conversation",
        )
        try:
            self.auth.save_chat(self.session, self.chat_id, title, self.messages)
            self.client.chat(self.models.currentText(), self.messages[:-1])
        except (ValueError, RuntimeError, AuthenticationError, SecureStoreError, sqlite3.Error) as error:
            self.messages.pop()
            self._request_failed(str(error))
            self._render_messages()
            return
        self._streaming = True
        self.send_button.setEnabled(False)
        self.cancel_button.setEnabled(True)
        self.status.setText("Waiting for local Ollama…")

    def _token_received(self, token: str) -> None:
        if not self.messages or self.messages[-1]["role"] != "assistant":
            return
        self.messages[-1]["content"] += token
        self._render_messages()

    def _request_failed(self, message: str) -> None:
        self._request_error = message
        self.status.setText(message)
        self.model_status.setText(message)

    def _request_finished(self) -> None:
        self._streaming = False
        self.send_button.setEnabled(self.session.role != "read_only")
        self.cancel_button.setEnabled(False)
        if self.messages:
            title = next(
                (item["content"][:60] for item in self.messages if item["role"] == "user"),
                "New conversation",
            )
            try:
                self.auth.save_chat(self.session, self.chat_id, title, self.messages)
            except (ValueError, AuthenticationError, SecureStoreError, sqlite3.Error) as error:
                QMessageBox.critical(self, "Secure storage error", str(error))
        self._refresh_history(self.chat_id)
        if self._request_error is None:
            self.status.setText("Ready — local Ollama only.")

    def _render_messages(self) -> None:
        blocks = []
        for item in self.messages:
            label = "You" if item["role"] == "user" else "Zirak AI"
            blocks.append(f"{label}:\n{item['content']}")
        self.transcript.setPlainText("\n\n".join(blocks))
        cursor = self.transcript.textCursor()
        cursor.movePosition(cursor.MoveOperation.End)
        self.transcript.setTextCursor(cursor)

    def _create_user(self) -> None:
        dialog = CreateUserDialog(self.auth, self.session)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self.status.setText("Account created.")
            self._refresh_accounts()

    def _refresh_accounts(self) -> None:
        self.account_list.clear()
        try:
            for account in self.auth.list_accounts(self.session):
                self.account_list.addItem(
                    f"{account['username']}  ·  {account['role'].replace('_', ' ').title()}"
                )
        except (AuthenticationError, SecureStoreError, sqlite3.Error) as error:
            QMessageBox.warning(self, "User list unavailable", str(error))

    def _refresh_audit_events(self) -> None:
        self.audit_list.clear()
        try:
            events = self.store.audit_events()
        except sqlite3.Error as error:
            QMessageBox.warning(self, "Audit logs unavailable", str(error))
            return
        for event in events[-100:]:
            actor = event["actor_id"][:12] if event["actor_id"] else "system"
            self.audit_list.addItem(
                f"{event['created_at']}  ·  {event['event_type']}  ·  {actor}"
            )
        if not events:
            self.audit_list.addItem("No audit events have been recorded.")

    def _refresh_audit_summary(self) -> None:
        healthy = self.store.verify_audit_chain()
        self.audit_summary.setText(
            "Audit chain integrity: VERIFIED"
            if healthy
            else "Audit chain integrity: FAILED — do not rely on this installation until reviewed."
        )

    def _copy_model_command(self) -> None:
        name, accepted = QInputDialog.getText(
            self,
            "Prepare an Ollama download command",
            "Model tag (for example deepseek-r1:1.5b):",
            text="deepseek-r1:1.5b",
        )
        if not accepted:
            return
        try:
            name = validate_ollama_model_name(name)
        except ValueError as error:
            QMessageBox.warning(self, "Invalid model name", str(error))
            return
        QGuiApplication.clipboard().setText(f"ollama pull {name}")
        QMessageBox.information(
            self,
            "Command copied",
            "The command was copied. Running it outside Secure Edition may contact "
            "Ollama's online model registry.",
        )

    def _change_password(self) -> None:
        dialog = QDialog(self)
        dialog.setWindowTitle("Change password")
        form = QFormLayout(dialog)
        current = QLineEdit()
        current.setEchoMode(QLineEdit.EchoMode.Password)
        new = QLineEdit()
        new.setEchoMode(QLineEdit.EchoMode.Password)
        confirm = QLineEdit()
        confirm.setEchoMode(QLineEdit.EchoMode.Password)
        form.addRow("Current password", current)
        form.addRow("New password", new)
        form.addRow("Confirm new password", confirm)
        save = QPushButton("Update password")
        form.addRow(save)
        save.clicked.connect(dialog.accept)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        if new.text() != confirm.text():
            QMessageBox.warning(self, "Password not changed", "The new passwords do not match.")
            return
        try:
            self.auth.change_password(self.session, current.text(), new.text())
        except (AuthenticationError, SecureStoreError, sqlite3.Error) as error:
            QMessageBox.warning(self, "Password not changed", str(error))
            return
        self.status.setText("Password updated.")

    def _check_expiry(self) -> None:
        if self.session.expires_at <= time.time():
            self.expire_session()

    def expire_session(self) -> None:
        if self.isVisible():
            self.auth.logout(self.session)
            QMessageBox.information(
                self, "Session expired", "Your session expired. Sign in again to continue."
            )
            self.close()

    def closeEvent(self, event) -> None:
        app = QApplication.instance()
        if app:
            app.removeEventFilter(self._watcher)
        self.auth.logout(self.session)
        super().closeEvent(event)


def run() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("Zirak AI Secure")
    app.setOrganizationName("Zirak AI Secure")
    app.setStyleSheet(
        """
        QWidget {
            background: #10131b;
            color: #e8eaf2;
            font-family: "Segoe UI";
            font-size: 10pt;
        }
        QFrame#secureSidebar {
            background: #141923;
            border-right: 1px solid #293142;
        }
        QLabel#brand {
            color: #f7f8fc;
            font-size: 21pt;
            font-weight: 700;
            letter-spacing: 1px;
        }
        QLabel#editionLabel, QLabel#navSection, QLabel#muted {
            color: #929bad;
        }
        QLabel#editionLabel {
            font-size: 8pt;
            font-weight: 600;
            letter-spacing: 1px;
        }
        QLabel#navSection {
            padding: 8px 8px 3px;
            font-size: 8pt;
            font-weight: 700;
            letter-spacing: 1px;
        }
        QLabel#offlineBadge {
            color: #8fe0bc;
            background: #1c302c;
            border: 1px solid #2a5147;
            border-radius: 12px;
            padding: 5px 10px;
        }
        QLabel#sidebarAccount {
            color: #dce1ea;
            background: #1a202b;
            border: 1px solid #2b3444;
            border-radius: 8px;
            padding: 10px;
        }
        QLabel#pageHeading {
            background: #141923;
            border-bottom: 1px solid #293142;
            color: #f7f8fc;
            font-size: 16pt;
            font-weight: 650;
        }
        QLabel#pageDescription {
            color: #aeb6c5;
            font-size: 10pt;
        }
        QLabel#notice, QLabel#detailPanel {
            background: #171e2a;
            border: 1px solid #2c3749;
            border-radius: 10px;
            padding: 16px;
            color: #d7dce6;
        }
        QPushButton#navButton {
            background: transparent;
            border: 1px solid transparent;
            border-radius: 7px;
            color: #c3cad6;
            padding: 8px 10px;
            text-align: left;
        }
        QPushButton#navButton:hover {
            background: #1d2532;
            color: #ffffff;
        }
        QPushButton#navButton:checked {
            background: #282345;
            border-color: #5145a0;
            color: #ffffff;
        }
        QPushButton#navButton:disabled {
            color: #687182;
            background: transparent;
        }
        QLineEdit, QComboBox, QPlainTextEdit, QListWidget {
            background: #191e29;
            border: 1px solid #303747;
            border-radius: 8px;
            padding: 8px;
            selection-background-color: #6757d9;
        }
        QListWidget::item {
            padding: 9px 7px;
            border-bottom: 1px solid #293142;
        }
        QListWidget::item:selected {
            background: #282345;
            border-radius: 5px;
        }
        QPushButton {
            background: #6757d9;
            border: 0;
            border-radius: 8px;
            padding: 9px 14px;
            font-weight: 600;
        }
        QPushButton:hover { background: #7869e5; }
        QPushButton:disabled { background: #343847; color: #a4a8b5; }
        QPushButton#primaryButton { background: #6757d9; }
        QScrollArea, QScrollArea > QWidget > QWidget { background: transparent; }
        QLabel { background: transparent; }
        """
    )
    instance_lock: QLockFile | None = None
    try:
        data_directory = default_data_directory()
        data_directory.mkdir(parents=True, exist_ok=True)
        instance_lock = QLockFile(str(data_directory / "instance.lock"))
        if not instance_lock.tryLock(0):
            QMessageBox.critical(
                None,
                "Zirak AI Secure is already running",
                "Close the other Secure Edition window before starting another instance.",
            )
            return 1
        store = SecureStore(
            data_directory / "secure.sqlite3",
            data_directory / "master.key.dpapi",
        )
        auth = AuthService(store)
        if not auth.has_accounts():
            setup = SetupDialog(auth)
            if setup.exec() != QDialog.DialogCode.Accepted:
                return 0
        login = LoginDialog(auth)
        if login.exec() != QDialog.DialogCode.Accepted or login.session is None:
            return 0
        window = SecureMainWindow(store, auth, login.session)
        window.show()
        show_first_launch_welcome(window)
        return app.exec()
    except (OSError, sqlite3.Error, CryptoError, SecureStoreError) as error:
        QMessageBox.critical(None, "Secure Edition could not start", str(error))
        return 1
    finally:
        if instance_lock is not None and instance_lock.isLocked():
            instance_lock.unlock()


if __name__ == "__main__":
    raise SystemExit(run())
