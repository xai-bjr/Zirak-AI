"""Temporary environment probe: writes capability report to an absolute path."""

import json
import os
import platform
import shutil
import subprocess
import sys

REPORT_PATH = r"C:\Users\Admin\zirak_env_report.json"


def run(command):
    try:
        result = subprocess.run(
            command, shell=True, capture_output=True, text=True, timeout=90
        )
        return ((result.stdout or "") + (result.stderr or "")).strip()
    except Exception as exc:  # noqa: BLE001
        return f"ERROR: {exc}"


def main():
    report = {
        "python": sys.version,
        "python_exe": sys.executable,
        "cwd": os.getcwd(),
        "platform": platform.platform(),
        "cpu_count": os.cpu_count(),
        "which_ollama": shutil.which("ollama"),
        "ollama_version": run("ollama --version"),
        "ollama_list": run("ollama list"),
        "nvidia_smi": run(
            "nvidia-smi --query-gpu=name,memory.total,driver_version --format=csv"
        ),
        "pip_list": run(f'"{sys.executable}" -m pip list'),
        "frozen_ok": True,
    }
    with open(REPORT_PATH, "w", encoding="utf-8") as handle:
        json.dump(report, handle, indent=2)
    print("wrote", REPORT_PATH)


if __name__ == "__main__":
    main()
    
