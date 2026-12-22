from fastapi import HTTPException
from sqlalchemy import exists, func, or_, select

from app.database import normalize
from app.models import Attachment, Category, Item, Location
from app.models import SoftwareInstallation as Software
from app.units import canonical


def get(db, model, key):
    row = db.get(model, key)
    if row is None:
        raise HTTPException(404, "Registro inexistente")
    return row


def tree(model, key):
    branch = select(model.id).where(model.id == key).cte(recursive=True)
    return select(
        branch.union(select(model.id).where(model.parent_id == branch.c.id)).c.id
    )


def contains(column, value):
    return func.normalized(column).contains(normalize(value), autoescape=True)


def listing(
    db, entity, limit, offset, descendants=False, software=None, version=None, **filters
):
    query = select(entity)
    if software or version:
        sub = select(Software.id).where(Software.item_id == Item.id)
        if software:
            sub = sub.where(contains(Software.name, software))
        if version:
            sub = sub.where(contains(Software.version, version))
        query = query.where(sub.exists())
    for key, value in filters.items():
        if value is None:
            continue
        if key == "available":
            free = func.round(Item.quantity * 1000000) > Item.assigned
            clause = free if value else ~free
        elif key in ("name", "brand", "model"):
            clause = contains(getattr(Item, key), value)
        elif key in ("tag", "attribute"):
            parts = (
                func.jsonb_array_elements_text(Item.tags).table_valued("value")
                if key == "tag"
                else func.jsonb_each_text(Item.specifications).table_valued(
                    "key", "value"
                )
            )
            clause = exists(
                select(1)
                .select_from(parts)
                .where(
                    func.normalized(parts.c.value) == normalize(value)
                    if key == "tag"
                    else or_(
                        contains(parts.c.key, value), contains(parts.c.value, value)
                    )
                )
            )
        elif descendants and key in ("category_id", "location_id"):
            clause = getattr(Item, key).in_(
                tree(Category if key == "category_id" else Location, value)
            )
        else:
            clause = getattr(entity, key) == value
        query = query.where(clause)
    return db.scalars(
        query.order_by(entity.name, entity.id).limit(limit).offset(offset)
    ).all()


def photos(db, key):
    return db.scalars(
        select(Attachment).where(Attachment.item_id == key).order_by(Attachment.id)
    ).all()


def differences(row, data):
    from app.schemas import ItemCreate

    def value(item, key):
        v = getattr(item, key)
        if key == "unit":
            return canonical(v)
        if key == "specifications":
            import json

            return json.dumps(v, sort_keys=True)
        return normalize(v) if key in ("name", "model", "brand", "serial_number") else v

    return [
        k
        for k in ItemCreate.model_fields
        if k != "quantity" and value(row, k) != value(data, k)
    ]


def compatible(row, data):
    return (
        not row.serial_number
        and row.tracking_type != "individual"
        and not differences(row, data)
    )


def candidates(db, data, destination=False):
    conditions = [func.normalized(Item.name) == normalize(data.name)]
    if data.model:
        conditions.append(func.normalized(Item.model) == normalize(data.model))
    if data.serial_number:
        conditions.append(
            func.normalized(Item.serial_number) == normalize(data.serial_number)
        )
    query = select(Item).where(or_(*conditions))
    if destination:
        query = query.where(Item.location_id == data.location_id)
    return db.scalars(
        query.order_by(
            Item.location_id.is_not_distinct_from(data.location_id).desc(),
            (Item.category_id == data.category_id).desc(),
            Item.id,
        ).limit(50)
    ).all()


def possible_matches(db, data):
    return sum(not differences(row, data) for row in candidates(db, data))
