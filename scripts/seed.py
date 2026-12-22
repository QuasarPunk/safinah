from sqlalchemy import select

from app.models import Category

groups = [
    ("Informática", "informatica", "Computadoras", "computadoras"),
    ("Electrónica", "electronica", "Sensores", "sensores"),
    ("Robótica", "robotica", "Actuadores", "actuadores"),
    ("Fabricación digital", "fabricacion-digital", "Filamentos", "filamentos"),
    ("Dispositivos móviles", "dispositivos-moviles", "Tablets", "tablets"),
    (
        "Herramientas e instrumentos",
        "herramientas-e-instrumentos",
        "Instrumentos",
        "instrumentos",
    ),
    ("Otros recursos", "otros-recursos", None, None),
]


def seed(db):
    for name, slug, child, code in groups:
        parent = db.scalar(
            select(Category).filter_by(workspace_id=db.info["space"], slug=slug)
        )
        if not parent:
            parent = Category(name=name, slug=slug)
            db.add(parent)
            db.flush()
        if child and not db.scalar(
            select(Category).filter_by(workspace_id=db.info["space"], slug=code)
        ):
            db.add(Category(name=child, slug=code, parent_id=parent.id))
    db.flush()
