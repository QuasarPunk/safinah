from decimal import Decimal
from uuid import UUID

from fastapi import APIRouter, Response
from sqlalchemy import select

from app.models import Item
from app.models import ItemRelation as Relation
from app.models import SoftwareInstallation as Software
from app.repositories.inventory import candidates, compatible, differences, get
from app.routes.api import DB
from app.schemas import ItemCreate, ItemRead
from app.schemas import operations as s
from app.services import operations as op
from app.services.templates import templates

router = APIRouter(prefix="/api")


@router.get("/templates")
def presets(db: DB):
    return templates


@router.post("/matches")
def matches(data: ItemCreate, db: DB, destination: bool = False):
    return [
        {
            "item": ItemRead.model_validate(row),
            "differences": differences(row, data),
            "compatible": compatible(row, data),
        }
        for row in candidates(db, data, destination)
    ]


@router.post("/items/{id}/stock/increase", response_model=ItemRead)
def increase(id: UUID, data: s.Increase, db: DB):
    return op.increase(db, id, data)


@router.post("/items/{id}/stock/decrease", response_model=ItemRead)
def decrease(id: UUID, data: s.Decrease, db: DB):
    return op.decrease(db, id, data)


@router.post("/items/{id}/stock/set", response_model=ItemRead)
def adjust(id: UUID, data: s.Adjustment, db: DB):
    return op.set_quantity(db, id, data)


@router.post("/items/{id}/move")
def move(id: UUID, data: s.Move, db: DB):
    return op.move(db, id, data)


@router.get("/items/{id}/software")
def software(id: UUID, db: DB):
    get(db, Item, id)
    return db.scalars(select(Software).filter_by(item_id=id)).all()


@router.post("/items/{id}/software", status_code=201)
def install(id: UUID, data: s.SoftwareCreate, db: DB):
    return op.software(db, id, data)


@router.patch("/software/{id}")
def edit_install(id: UUID, data: s.SoftwarePatch, db: DB):
    return op.software(db, id, data, True)


@router.delete("/software/{id}")
def uninstall(id: UUID, db: DB):
    op.delete_link(db, Software, id)
    return Response(status_code=204)


@router.get("/items/{id}/relations")
def relations(id: UUID, db: DB):
    get(db, Item, id)
    return [
        dict(
            id=edge.id,
            **s.RelationCreate.model_validate(edge).model_dump(mode="json"),
            source=get(db, Item, edge.source_item_id).name,
            target=get(db, Item, edge.target_item_id).name,
        )
        for edge in op.edges(db, id)
    ]


@router.post("/relations", status_code=201)
def relate(data: s.RelationCreate, db: DB):
    return op.relation(db, data)


@router.patch("/relations/{id}")
def edit_relation(id: UUID, data: s.RelationPatch, db: DB):
    return op.relation(db, data, id)


@router.delete("/relations/{id}")
def unlink(id: UUID, db: DB):
    op.delete_link(db, Relation, id)
    return Response(status_code=204)


@router.post("/items/{id}/combine", response_model=ItemRead)
def combine(id: UUID, data: ItemCreate, db: DB, expected: Decimal | None = None):
    return op.combine(db, id, data, expected)
