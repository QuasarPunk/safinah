from sqlalchemy import select

from app.models import (
    Category,
    Item,
    ItemRelation,
    Location,
    SoftwareInstallation,
    Workspace,
)
from app.schemas import ItemCreate
from app.services.identity import bootstrap, manage


def demo(db, provider, password):
    titles = {"Demo A", "Demo B"}
    existing = set(db.scalars(select(Workspace.name)))
    if existing == titles:
        return
    if existing:
        raise ValueError("Se requiere un proyecto vacío de demostración")
    for letter in ("a", "b"):
        name = "demo_admin_" + letter
        _, space = bootstrap(
            db, provider, "Demo " + letter.upper(), name, password(name), "seed"
        )
        member = "demo_member_" + letter
        manage(db, provider, member, "member", "create", password(member))
        location = Location(name="Banco")
        db.add(location)
        db.flush()

        def add(label, group, space=space, location=location, **fields):
            category = db.scalar(
                select(Category.id).filter_by(workspace_id=space.id, slug=group)
            )
            item = Item(
                **ItemCreate(
                    name=label, category_id=category, location_id=location.id, **fields
                ).model_dump()
            )
            db.add(item)
            db.flush()
            return item.id

        add("Resistencias de 100 Ω", "electronica", tracking_type="stock", quantity=200)
        add("Arduino UNO", "electronica", operational_status="defective")
        add("Microservos", "actuadores", tracking_type="stock", quantity=12)
        add(
            "Filamento PLA negro",
            "filamentos",
            tracking_type="consumable",
            quantity="1.25",
            unit="kg",
        )
        add("Ender 3 Pro", "fabricacion-digital")
        add("Llave Allen de 12 mm", "instrumentos")
        add("Pieza impresa en 3D", "otros-recursos")
        pc = add("PC", "computadoras")
        for label in ("SSD", "RAM 16 GB"):
            part = add(label, "informatica")
            db.add(
                ItemRelation(
                    source_item_id=part,
                    target_item_id=pc,
                    relation_type="component_of",
                    quantity=1,
                )
            )
        db.add(SoftwareInstallation(item_id=pc, name="Linux"))
        db.flush()
