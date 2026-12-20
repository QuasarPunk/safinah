import ctypes
import os
import subprocess
import sys
from pathlib import Path


def launch():
    folder = (
        Path(sys.executable if getattr(sys, "frozen", False) else __file__)
        .resolve()
        .parent
    )
    root = folder.parent if folder.name in ("dist", "launcher") else folder
    python = root / ".venv/Scripts/pythonw.exe"
    if not python.is_file() or not (root / "app/desktop/__main__.py").is_file():
        raise FileNotFoundError
    if not ctypes.windll.kernel32.SetDllDirectoryW(None):
        raise OSError
    env = {
        k: v
        for k, v in os.environ.items()
        if not k.startswith("_PYI")
        and k not in ("PYTHONHOME", "PYTHONPATH", "_MEIPASS2")
    }
    if hasattr(sys, "_MEIPASS"):
        env["PATH"] = os.pathsep.join(
            p for p in env.get("PATH", "").split(os.pathsep) if sys._MEIPASS not in p
        )
    # A moved or broken venv can still contain the redirector executable.
    check = subprocess.run(
        [
            str(python),
            "-E",
            "-s",
            "-c",
            "import sys;sys.exit(sys.version_info < (3,12) or sys.prefix==sys.base_prefix)",
        ],
        cwd=root,
        env=env,
        creationflags=subprocess.CREATE_NO_WINDOW,
        check=False,
        timeout=12,
    )
    if check.returncode:
        raise OSError
    subprocess.Popen(
        [str(python), "-E", "-s", "-m", "app.desktop"],
        cwd=root,
        env=env,
        creationflags=subprocess.CREATE_NO_WINDOW,
    )


if __name__ == "__main__":
    try:
        launch()
    except (OSError, subprocess.TimeoutExpired):
        ctypes.windll.user32.MessageBoxW(
            None,
            "No se encuentra el proyecto o su entorno .venv. Conservá Safinah.exe en dist y consultá docs/DESKTOP.md.",
            "Safinah",
            16,
        )
