from fastapi import HTTPException
from sqlalchemy import select

from app.models import Attachment, Item


def get(db, model, key):
    row = db.get(model, key)
    if row is None:
        raise HTTPException(404, "Registro inexistente")
    return row


def listing(db, model, limit, offset, **filters):
    query = select(model)
    for key, value in filters.items():
        if value is None:
            continue
        if key == "available":
            query = query.where(Item.quantity > 0 if value else Item.quantity == 0)
        elif key == "name":
            query = query.where(Item.name.icontains(value, autoescape=True))
        else:
            query = query.where(getattr(model, key) == value)
    return db.scalars(
        query.order_by(model.name, model.id).limit(limit).offset(offset)
    ).all()


def photos(db, key):
    return db.scalars(
        select(Attachment).where(Attachment.item_id == key).order_by(Attachment.id)
    ).all()


def possible_matches(db, data):
    candidates = db.scalars(
        select(Item).filter_by(
            **{
                key: getattr(data, key)
                for key in (
                    "name",
                    "category_id",
                    "location_id",
                    "model",
                    "brand",
                    "serial_number",
                    "condition",
                )
            }
        )
    )
    return sum(row.specifications == data.specifications for row in candidates)
