"""Windows-only integration check. Uses synthetic data and a temporary WebView2 debug port."""

import ctypes as ct
import os
import socket
import subprocess
import tempfile
import time
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import urlopen
from uuid import uuid4

from alembic.config import Config
from playwright.sync_api import sync_playwright
from sqlalchemy.orm import Session

from alembic import command
from app.config import ROOT, Settings
from app.database import connect
from app.models import Location
from scripts.seed import seed

user = ct.windll.user32
kernel = ct.windll.kernel32


def windows():
    found = {}

    @ct.WINFUNCTYPE(ct.c_bool, ct.c_void_p, ct.c_void_p)
    def collect(hwnd, _):
        title = ct.create_unicode_buffer(256)
        user.GetWindowTextW(hwnd, title, 256)
        if title.value == "Safinah" and user.IsWindowVisible(hwnd):
            pid = ct.c_ulong()
            user.GetWindowThreadProcessId(hwnd, ct.byref(pid))
            found[hwnd] = pid.value
        return True

    user.EnumWindows(collect, 0)
    return found


def wait(check, timeout=25):
    until = time.monotonic() + timeout
    while time.monotonic() < until:
        try:
            value = check()
            if value:
                return value
        except OSError:
            pass
        time.sleep(0.2)
    raise TimeoutError(str(check))


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def dialog_text(hwnd):
    text = ct.create_unicode_buffer(800)
    user.GetDlgItemTextW(hwnd, 65535, text, 800)
    return text.value


def start(folder, invalid=False):
    before = windows()
    port = free_port()
    env = os.environ | {
        "SAFINAH_DATABASE": str(folder / "test.db"),
        "SAFINAH_UPLOADS": str(folder / "photos"),
        "WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS": f"--remote-debugging-port={port}",
    }
    if invalid:
        env["SAFINAH_MAX_BYTES"] = "0"
    subprocess.run(
        [str(ROOT / "dist/Safinah.exe")], cwd=folder, env=env, check=True, timeout=20
    )
    hwnd = wait(lambda: next((h for h in windows() if h not in before), None))
    return hwnd, windows()[hwnd], f"http://127.0.0.1:{port}"


def smoke(folder):
    os.chdir(ROOT)
    settings = Settings(database=folder / "test.db", uploads=folder / "photos")
    cfg = Config("alembic.ini")
    cfg.attributes["settings"] = settings
    command.upgrade(cfg, "head")
    engine = connect(settings)
    marker = uuid4().hex
    with Session(engine) as db:
        db.add(Location(name=marker))
        seed(db)
    engine.dispose()
    with socket.socket() as occupied, sync_playwright() as pw:
        try:
            occupied.bind(("127.0.0.1", 8000))
        except OSError:
            occupied.bind(("127.0.0.1", 0))
        occupied.listen()
        print("Puerto ocupado", occupied.getsockname())
        for crash in (False, True, False):
            hwnd, pid, debug = start(folder)
            print("Ventana", hwnd, pid, dialog_text(hwnd))
            handle = kernel.OpenProcess(0x100001, False, pid)
            assert handle
            owned = False
            try:
                wait(
                    lambda debug=debug: (
                        urlopen(debug + "/json/version", timeout=0.5).status == 200
                    )
                )
                browser = pw.chromium.connect_over_cdp(debug, timeout=8000)
                page = browser.contexts[0].pages[0]
                page.set_default_timeout(8000)
                page.on("pageerror", lambda e: print("JS", str(e)[:120]))
                page.wait_for_url("**/inventario")
                page.locator("#results table, #results p").first.wait_for()
                assert marker in page.locator("select[name=location_id]").inner_text()
                url = urlsplit(page.url)
                assert url.hostname == "127.0.0.1"
                # Confirm that the native process owns the temporary app before close/termination.
                owner = subprocess.check_output(
                    [
                        "powershell.exe",
                        "-NoProfile",
                        "-NonInteractive",
                        "-Command",
                        f"(Get-NetTCPConnection -LocalAddress 127.0.0.1 -LocalPort {url.port} -State Listen).OwningProcess",
                    ],
                    timeout=15,
                )
                if int(owner) != pid:
                    raise RuntimeError("Propietario inesperado")
                owned = True
                print("Disponibilidad", url.port)
                if not (folder / "photos").exists() or not list(
                    (folder / "photos").glob("*.jpeg")
                ):
                    other, _, _ = start(folder)
                    print("Segunda apertura", dialog_text(other))
                    assert "ya est" in dialog_text(other)
                    user.PostMessageW(other, 0x10, 0, 0)
                    wait(lambda other=other: other not in windows())
                    page.locator('a[href="/inventario/nuevo"]').click()
                    page.fill("#item [name=name]", "Equipo temporal")
                    page.select_option(
                        "#item [name=category_id]", label="Informática / Computadoras"
                    )
                    page.locator("#specs input[placeholder=Valor]").first.fill("Prueba")
                    page.click("#item .primary")
                    page.set_input_files(
                        "#upload input", ROOT / "Archivos/Logo_Safinah.jpeg"
                    )
                    page.click("#upload button")
                else:
                    page.get_by_text("Equipo temporal", exact=True).click()
                page.locator(".photo").wait_for()
                wait(
                    lambda page=page: page.locator(".photo").first.evaluate(
                        "(img)=>img.naturalWidth>0"
                    )
                )
                assert (
                    page.locator("#specs input[placeholder=Valor]").first.input_value()
                    == "Prueba"
                )
                page.locator(".photo").click()
                page.locator("dialog.preview button").click()
                print("Foto y atributos visibles")
                # Attempt navigation to a different loopback origin owned by this test.
                before = page.url
                page.evaluate(
                    "(port)=>{location.assign('http://127.0.0.1:'+port+'/external')}",
                    occupied.getsockname()[1],
                )
                page.wait_for_timeout(350)
                assert page.url == before
                occupied.settimeout(0.25)
                try:
                    conn, _ = occupied.accept()
                except TimeoutError:
                    pass
                else:
                    with conn:
                        conn.settimeout(1)
                        try:
                            payload = conn.recv(8)
                        except (TimeoutError, ConnectionResetError):
                            payload = b""
                        print("Conexión especulativa, bytes de solicitud", len(payload))
                        assert not payload
                assert page.url == before
                assert page.locator("#item").is_visible()
                print("Navegación externa bloqueada")
                if crash:
                    assert windows().get(hwnd) == pid
                    assert kernel.TerminateProcess(handle, 1)
                else:
                    user.PostMessageW(hwnd, 0x10, 0, 0)
                assert kernel.WaitForSingleObject(handle, 18000) == 0
                with socket.socket() as probe:
                    assert probe.connect_ex(("127.0.0.1", url.port)) != 0
                with socket.socket() as reused:
                    reused.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
                    reused.bind(("127.0.0.1", url.port))
                    reused.listen()
                assert occupied.getsockname()
                print("Proceso y servidor cerrados", crash)
            finally:
                if owned and windows().get(hwnd) == pid:
                    user.PostMessageW(hwnd, 0x10, 0, 0)
                kernel.WaitForSingleObject(handle, 15000)
                kernel.CloseHandle(handle)
        hwnd, _, _ = start(folder, True)
        print("Configuración inválida", dialog_text(hwnd))
        assert "ValidationError" in dialog_text(hwnd)
        user.PostMessageW(hwnd, 0x10, 0, 0)
        wait(lambda: hwnd not in windows())


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(prefix="Safinah prueba ñ ") as tmp:
        smoke(Path(tmp))
