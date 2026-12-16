from PySide6.QtCore import QSettings
from PySide6.QtWidgets import QMessageBox, QWidget


_WELCOME_SHOWN_KEY = "welcome/creator_notice_shown"


def show_first_launch_welcome(parent: QWidget | None = None) -> None:
    settings = QSettings()
    if settings.value(_WELCOME_SHOWN_KEY, False, type=bool):
        return

    QMessageBox.information(
        parent,
        "Welcome to Zirak AI",
        "Zirak AI is created by a 15-year-old Pakistani boy from Islamabad. "
        "I am ambitious about building more projects like this, and your "
        "encouragement, feedback, and support motivate me to keep making free "
        "tools, fixing bugs, and making the project easier to use.\n\n"
        "Thank you for trying Zirak AI and supporting its development!",
    )
    settings.setValue(_WELCOME_SHOWN_KEY, True)
    settings.sync()
