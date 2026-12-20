from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import Settings
from app.database import connect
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
        parent = db.scalar(select(Category).filter_by(slug=slug))
        if not parent:
            parent = Category(name=name, slug=slug)
            db.add(parent)
            db.flush()
        if child and not db.scalar(select(Category).filter_by(slug=code)):
            db.add(Category(name=child, slug=code, parent_id=parent.id))
    db.commit()


if __name__ == "__main__":
    with Session(connect(Settings())) as db:
        seed(db)
