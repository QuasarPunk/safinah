import ctypes
import os
import winreg

from alembic.config import Config
from alembic.runtime.migration import MigrationContext
from alembic.script import ScriptDirectory
from sqlalchemy import inspect
from sqlalchemy.orm import Session

from alembic import command
from app.config import ROOT, Settings
from app.database import connect
from app.desktop.instance import single_instance
from app.desktop.server import LocalServer
from app.models import Base
from scripts.seed import seed


def message(text, ask=False):
    return (
        ctypes.windll.user32.MessageBoxW(
            None, text, "Safinah", 0x10000 | (0x124 if ask else 0x40)
        )
        == 6
    )


def runtime():
    for hive in (winreg.HKEY_CURRENT_USER, winreg.HKEY_LOCAL_MACHINE):
        try:
            with winreg.OpenKey(
                hive,
                r"SOFTWARE\Microsoft\EdgeUpdate\Clients\{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}",
                0,
                winreg.KEY_READ | winreg.KEY_WOW64_32KEY,
            ) as key:
                if int(winreg.QueryValueEx(key, "pv")[0].split(".")[0]) >= 86:
                    return True
        except OSError:
            pass
    return False


def prepare(settings):
    config = Config(str(ROOT / "alembic.ini"))
    config.attributes["settings"] = settings
    scripts = ScriptDirectory.from_config(config)
    head = scripts.get_current_head()
    fresh = not settings.database.exists() or settings.database.stat().st_size == 0
    settings.database.parent.mkdir(parents=True, exist_ok=True)
    settings.uploads.mkdir(parents=True, exist_ok=True)
    if (
        not all(
            os.access(p, os.W_OK) for p in (settings.database.parent, settings.uploads)
        )
        or not fresh
        and not os.access(settings.database, os.W_OK)
    ):
        raise PermissionError
    engine = connect(settings)
    try:
        if not fresh:
            with engine.connect() as conn:
                revision = MigrationContext.configure(conn).get_current_revision()
                if not revision or revision not in {
                    r.revision for r in scripts.walk_revisions()
                }:
                    message(
                        "Base sin revisión reconocida. Revisá la configuración y Alembic."
                    )
                    return False
        if fresh or revision != head:
            if not message(
                "¿Inicializar inventario vacío con categorías base?"
                if fresh
                else "Esta base requiere migración. Se recomienda una copia previa. ¿Actualizar ahora?",
                True,
            ):
                return False
            command.upgrade(config, "head")
        with engine.connect() as conn:
            if MigrationContext.configure(
                conn
            ).get_current_revision() != head or not set(Base.metadata.tables) <= set(
                inspect(conn).get_table_names()
            ):
                raise RuntimeError
            for table in Base.metadata.sorted_tables:
                if not set(table.columns.keys()) <= {
                    col["name"] for col in inspect(conn).get_columns(table.name)
                }:
                    raise RuntimeError
        if fresh:
            with Session(engine) as db:
                seed(db)
        return True
    finally:
        engine.dispose()


def main():
    import webview

    os.chdir(ROOT)
    settings = Settings()
    with single_instance(settings.database.parent) as acquired:
        if not acquired:
            message("Safinah ya está abierto para estos datos.")
            return
        if not runtime():
            message(
                "Instalá Microsoft Edge WebView2 Runtime (Evergreen) desde https://developer.microsoft.com/microsoft-edge/webview2/ y volvé a abrir Safinah."
            )
            return
        if not prepare(settings):
            return
        from app.main import app

        app.state.desktop = True
        server = LocalServer(app)
        try:
            server.start()
            url = server.url
            user = ctypes.windll.user32
            window = webview.create_window(
                "Safinah",
                url + "/inventario",
                width=min(1280, user.GetSystemMetrics(0)),
                height=min(800, user.GetSystemMetrics(1) - 60),
                min_size=(800, 600),
            )

            def restrict(sender, args):
                if not str(args.Uri).startswith(url + "/"):
                    args.Cancel = True

            def ready(sender, args):
                if args.IsSuccess:
                    core = sender.CoreWebView2

                    def deny_external(_, event):
                        if not str(event.Request.Uri).startswith(url + "/"):
                            event.Response = core.Environment.CreateWebResourceResponse(
                                None, 403, "Forbidden", ""
                            )

                    core.WebResourceRequested += deny_external
                else:
                    message(
                        "Falló el inicio de WebView2. Repará el runtime de Microsoft Edge."
                    )
                    window.destroy()

            def bind():
                window.native.browser.webview.NavigationStarting += restrict
                window.native.browser.webview.CoreWebView2InitializationCompleted += (
                    ready
                )

            window.events.before_show += bind
            webview.start(
                gui="edgechromium",
                private_mode=True,
                icon=str(ROOT / "app/static/assets/safinah.ico"),
            )
        finally:
            if not server.stop():
                message(
                    "Se agotó el tiempo de cierre. Revisá la última operación al volver a abrir."
                )
                os._exit(1)
