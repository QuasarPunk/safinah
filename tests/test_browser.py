import socket
import threading
import time
from io import BytesIO
from uuid import uuid4

import pytest
import uvicorn
from PIL import Image

from scripts.smoke_web import exercise


def test_browser(c):
    playwright = pytest.importorskip("playwright.sync_api")
    state = c.app.state
    assert c.post("/api/locations", json={"name": "Banco"}).is_success
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        url = f"http://127.0.0.1:{sock.getsockname()[1]}"
        state.settings.origin = url
        from app.main import create_app

        def start(app):
            server = uvicorn.Server(
                uvicorn.Config(
                    app,
                    access_log=False,
                    proxy_headers=False,
                    log_level="error",
                    timeout_graceful_shutdown=2,
                    timeout_keep_alive=1,
                )
            )
            thread = threading.Thread(
                target=server.run, kwargs={"sockets": [sock]}, daemon=True
            )
            thread.start()
            for _ in range(100):
                if server.started:
                    return server, thread
                time.sleep(0.05)
            raise RuntimeError("Uvicorn no inició")

        server, thread = start(c.app)
        restarted = None
        try:
            with playwright.sync_playwright() as p:
                browser = p.chromium.launch(channel="msedge", headless=True)

                def enter(name):
                    page = browser.new_page(viewport={"width": 1280, "height": 800})
                    page.set_default_timeout(7000)
                    page.goto(url + "/ingreso")
                    page.wait_for_load_state("networkidle")
                    page.fill("[name=username]", name)
                    page.fill("[name=password]", state.password)
                    page.click("#signin button")
                    if name == "tester":
                        new = str(uuid4())
                        page.fill("[name=current]", state.password)
                        page.fill("[name=password]", new)
                        page.click("form .primary")
                        page.wait_for_url("**/ingreso")
                        page.wait_for_load_state("networkidle")
                        page.fill("[name=username]", name)
                        page.fill("[name=password]", new)
                        page.click("#signin button")
                    page.click("#spaces button")
                    page.wait_for_url("**/inventario")
                    return page

                admin = enter("admin_a")
                admin.goto(url + "/administracion")
                admin.fill("[name=username]", "tester")
                admin.fill("[name=password]", state.password)
                admin.click("form button")
                admin.wait_for_selector("[data-user=tester]")
                page = enter("tester")
                exercise(page, url)
                page.goto(url + "/inventario")
                page.get_by_text("PC", exact=True).first.click()
                assert page.locator("#delete").is_disabled()
                buf = BytesIO()
                Image.new("RGB", (10, 10)).save(buf, "PNG")
                page.set_input_files(
                    "#upload input",
                    {
                        "name": "test.png",
                        "mimeType": "image/png",
                        "buffer": buf.getvalue(),
                    },
                )
                page.click("#upload button")
                assert page.locator(".photo").evaluate(
                    "async i=>{await i.decode();return i.naturalWidth===10}"
                )
                server.should_exit = True
                thread.join(10)
                assert not thread.is_alive()
                old = url
                sock = socket.socket()
                sock.bind(("127.0.0.1", 0))
                url = f"http://127.0.0.1:{sock.getsockname()[1]}"
                state.settings.origin = url
                restarted = create_app(state.settings)
                restarted.state.provider = state.provider
                server, thread = start(restarted)
                admin.goto(url + "/administracion")
                page.goto(page.url.replace(old, url))
                assert page.locator("#item [name=name]").input_value() == "PC"
                page.goto(url + "/registro")
                page.locator(".event").first.wait_for()
                assert "tester" in page.locator(".event").first.inner_text()
                page.set_viewport_size({"width": 360, "height": 760})
                for _ in range(2):
                    assert page.evaluate(
                        "document.documentElement.scrollWidth<=innerWidth"
                    )
                    assert page.locator(".brand img").evaluate(
                        "i=>i.naturalWidth===1024 && getComputedStyle(i).filter==='none'"
                    )
                    page.click("#theme")
                assert page.goto(url + "/administracion").status == 403
                assert (
                    page.request.post(
                        url + "/api/spaces/" + str(uuid4()),
                        headers={"Origin": url, "X-Safinah": "1"},
                    ).status
                    == 403
                )
                admin.on("dialog", lambda d: d.accept())
                admin.click("[data-user=tester] .danger")
                admin.wait_for_selector("[data-user=admin_a]")
                admin.wait_for_selector("[data-user=tester]", state="detached")
                assert page.goto(url + "/inventario").status == 403
                browser.close()
        finally:
            server.should_exit = True
            thread.join(10)

            if restarted:
                restarted.state.engine.dispose()
