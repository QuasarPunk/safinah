from fastapi import HTTPException
from sqlalchemy import text

from app.repositories.inventory import get


def save(db, model, data, key=None):
    db.execute(text("BEGIN IMMEDIATE"))
    row = model() if key is None else get(db, model, key)
    changes = data.model_dump(exclude_unset=key is not None)
    if changes.get("parent_id"):
        parent = changes["parent_id"]
        seen = {key}
        while parent:
            if parent in seen:
                raise HTTPException(409, "La jerarquía formaría un ciclo")
            seen.add(parent)
            parent = get(db, model, parent).parent_id
    for field, value in changes.items():
        setattr(row, field, value)
    db.add(row)
    db.commit()
    return row
