import os
from pathlib import Path


ENVIRONMENT_VARIABLE = "OLLAMA_MODELS"


def current_ollama_models_directory() -> Path:
    configured = _read_user_environment_variable() or os.environ.get(
        ENVIRONMENT_VARIABLE
    )
    if configured:
        return Path(configured).expanduser()
    return Path.home() / ".ollama" / "models"


def apply_current_ollama_models_directory() -> Path:
    directory = current_ollama_models_directory()
    os.environ[ENVIRONMENT_VARIABLE] = str(directory)
    return directory


def set_ollama_models_directory(directory: str | Path) -> Path:
    if not isinstance(directory, (str, Path)):
        raise ValueError("Choose a valid Ollama models folder.")
    selected = Path(directory).expanduser()
    if not selected.is_absolute():
        raise ValueError("The Ollama models folder must be an absolute path.")
    try:
        selected = selected.resolve(strict=False)
        if selected.exists() and not selected.is_dir():
            raise ValueError("The Ollama models path exists but is not a folder.")
        selected.mkdir(parents=True, exist_ok=True)
    except OSError as error:
        raise OSError(f"Could not prepare the Ollama models folder: {error}") from error

    value = str(selected)
    if os.name == "nt":
        _write_user_environment_variable(value)
        _broadcast_environment_change()
    os.environ[ENVIRONMENT_VARIABLE] = value
    return selected


def _read_user_environment_variable() -> str | None:
    if os.name != "nt":
        return None
    import winreg

    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as key:
            value, _ = winreg.QueryValueEx(key, ENVIRONMENT_VARIABLE)
    except FileNotFoundError:
        return None
    return value if isinstance(value, str) and value.strip() else None


def _write_user_environment_variable(value: str) -> None:
    import winreg

    try:
        with winreg.CreateKeyEx(
            winreg.HKEY_CURRENT_USER,
            "Environment",
            0,
            winreg.KEY_SET_VALUE,
        ) as key:
            winreg.SetValueEx(
                key,
                ENVIRONMENT_VARIABLE,
                0,
                winreg.REG_SZ,
                value,
            )
    except OSError as error:
        raise OSError(
            f"Could not save {ENVIRONMENT_VARIABLE} for the current Windows user: {error}"
        ) from error


def _broadcast_environment_change() -> None:
    if os.name != "nt":
        return
    import ctypes
    from ctypes import wintypes

    result = ctypes.c_size_t()
    send_message = ctypes.windll.user32.SendMessageTimeoutW
    send_message.argtypes = [
        wintypes.HWND,
        wintypes.UINT,
        ctypes.c_size_t,
        wintypes.LPCWSTR,
        wintypes.UINT,
        wintypes.UINT,
        ctypes.POINTER(ctypes.c_size_t),
    ]
    send_message.restype = ctypes.c_size_t
    send_message(
        wintypes.HWND(0xFFFF),
        0x001A,
        0,
        "Environment",
        0x0002,
        2000,
        ctypes.byref(result),
    )
