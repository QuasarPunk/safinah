"""Exercise the desktop-sized web UI on an isolated inventory."""

import os
from pathlib import Path
from tempfile import TemporaryDirectory

from alembic.config import Config
from playwright.sync_api import sync_playwright
from sqlalchemy.orm import Session

from alembic import command
from app.config import Settings
from app.database import connect
from app.desktop.server import LocalServer
from app.models import Location
from scripts.seed import seed


def exercise(page, url):
    page.set_default_timeout(5000)
    page.on("pageerror", lambda exc: print("Error JS", str(exc)))
    page.on("dialog", lambda dialog: dialog.accept())

    def save(selector):
        with page.expect_navigation():
            page.click(selector)

    def add(name, stock=False):
        page.goto(url + "/inventario/nuevo")
        page.fill("#item [name=name]", name)
        page.select_option(
            "#item [name=category_id]", label="Informática / Computadoras"
        )
        if stock:
            page.select_option("[name=tracking_type]", "stock")
            page.fill("#item [name=quantity]", "10")
        save("#item .primary")
        page.locator("#stock").wait_for()
        return page.url

    device = add("PC")
    page.click("#software summary")
    page.fill("#software [name=name]", "Aplicación")
    page.fill("#software [name=version]", "2024")
    save("#software button")
    page.click("#software summary")
    page.locator("#software .actions").get_by_text("Aplicación", exact=False).wait_for()
    print("Software OK")
    batch = add("Componentes", True)
    for action, delta, total in [
        ("increase", 5, 15),
        ("decrease", 2, 13),
        ("set", 9, 9),
        ("split", 3, 6),
    ]:
        page.select_option("#stock [name=action]", action)
        page.fill("#stock [name=quantity]", str(delta))
        if action == "split":
            page.select_option("#stock [name=location_id]", label="Banco")
        save("#stock button")
        assert float(page.locator("#item [name=quantity]").input_value()) == total
    print("Existencias y división OK")
    page.click("#relations summary")
    page.select_option("#relations [name=other]", device.split("/")[-1])
    page.select_option("#relations [name=relation_type]", "component_of")
    page.fill("#relations [name=quantity]", "2")
    save("#relations button")
    page.get_by_text("Libres · 4", exact=False).wait_for()
    print("Relación y disponibilidad OK")
    page.goto(url + "/inventario/nuevo")
    page.fill("#item [name=name]", "Componentes")
    page.select_option("#item [name=category_id]", label="Informática / Computadoras")
    page.select_option("[name=tracking_type]", "stock")
    page.click("#item .primary")
    page.locator("dialog summary").first.click()
    save("dialog details[open] button")
    assert batch == page.url
    assert float(page.locator("#item [name=quantity]").input_value()) == 7
    print("Coincidencias OK")
    page.goto(url + "/categorias")
    page.fill("#editor [name=name]", "Resistencias especiales")
    page.click("#editor summary")
    page.select_option('#editor [aria-label="Plantilla"]', "resistencias")
    save("#editor .primary")
    page.goto(url + "/inventario/nuevo")
    page.select_option("#item [name=category_id]", label="Resistencias especiales")
    page.get_by_text("Resistencia (Ω)").wait_for()
    print("Plantillas OK")


def smoke(folder):
    os.environ.update(
        SAFINAH_DATABASE=str(folder / "web.db"), SAFINAH_UPLOADS=str(folder / "photos")
    )
    settings = Settings()
    cfg = Config("alembic.ini")
    cfg.attributes["settings"] = settings
    command.upgrade(cfg, "head")
    engine = connect(settings)
    with Session(engine) as db:
        db.add(Location(name="Banco"))
        seed(db)
    engine.dispose()
    from app.main import app

    server = LocalServer(app)
    try:
        server.start()
        with sync_playwright() as p:
            browser = p.chromium.launch(channel="msedge", headless=True)
            page = browser.new_page(viewport={"width": 1280, "height": 800})
            try:
                exercise(page, server.url)
            except Exception:
                print(page.locator("#error").text_content())
                raise
            finally:
                browser.close()
    finally:
        assert server.stop()


if __name__ == "__main__":
    with TemporaryDirectory() as tmp:
        smoke(Path(tmp))
