import ctypes
import os
import sys

if sys.stdout is None:
    sys.stdout = open(os.devnull, "w")  # noqa: SIM115 - process lifetime stream
if sys.stderr is None:
    sys.stderr = open(os.devnull, "w")  # noqa: SIM115 - process lifetime stream
try:
    from app.desktop.application import main

    main()
except Exception as exc:  # noqa: BLE001 - graphical startup boundary
    ctypes.windll.user32.MessageBoxW(
        None,
        "No se pudo iniciar Safinah ("
        + type(exc).__name__
        + "). Revisá .venv, dependencias desktop, permisos, rutas y esquema Alembic. Consultá docs/DESKTOP.md.",
        "Safinah",
        0x10010,
    )
    sys.exit(1)
