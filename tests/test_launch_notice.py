from shared_core import launch_notice


def test_creator_welcome_is_only_shown_once(monkeypatch):
    settings_values = {}
    shown_messages = []

    class FakeSettings:
        def value(self, key, default, type):
            return settings_values.get(key, default)

        def setValue(self, key, value):
            settings_values[key] = value

        def sync(self):
            pass

    class FakeMessageBox:
        @staticmethod
        def information(parent, title, message):
            shown_messages.append((parent, title, message))

    monkeypatch.setattr(launch_notice, "QSettings", FakeSettings)
    monkeypatch.setattr(launch_notice, "QMessageBox", FakeMessageBox)
    parent = object()

    launch_notice.show_first_launch_welcome(parent)
    launch_notice.show_first_launch_welcome(parent)

    assert len(shown_messages) == 1
    assert shown_messages[0][0] is parent
    assert "15-year-old Pakistani boy from Islamabad" in shown_messages[0][2]
    assert settings_values["welcome/creator_notice_shown"] is True
