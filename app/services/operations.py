from fastapi import HTTPException
from pydantic import ValidationError
from sqlalchemy import or_, select, text

from app.models import Item, Location
from app.models import ItemRelation as Relation
from app.models import SoftwareInstallation as Software
from app.repositories.inventory import candidates, compatible, get, normalize
from app.schemas import ItemCreate
from app.schemas.operations import RelationCreate, SoftwareCreate
from app.services.templates import check_specs
from app.units import canonical, convert


def require(condition, message):
    if not condition:
        raise HTTPException(409, message)


def validated(model, fields):
    try:
        return model.model_validate(fields)
    except ValidationError as exc:
        raise HTTPException(422, exc.errors()[0]["msg"]) from exc


def update(db, row, data):
    for k, v in data.items():
        setattr(row, k, v)
    db.add(row)
    db.flush()
    db.refresh(row)
    db.commit()
    return row


def patch_item(db, key, data):
    db.execute(text("BEGIN IMMEDIATE"))
    row = get(db, Item, key)
    changes = data.model_dump(exclude_unset=True)
    checked = validated(
        ItemCreate,
        {k: changes.get(k, getattr(row, k)) for k in ItemCreate.model_fields},
    )
    if checked.location_id != row.location_id:
        require(
            not candidates(db, checked, True),
            "Hay coincidencias. Usá la operación de traslado",
        )
    check_specs(db, checked, row.specifications)
    require(
        checked.quantity >= row.quantity - row.free_quantity, "Hay unidades asignadas"
    )
    require(
        checked.unit == canonical(row.unit) or not row.quantity,
        "Vaciá las existencias antes de cambiar la unidad",
    )
    require(
        checked.tracking_type == "individual"
        or not db.scalar(select(Software.id).filter_by(item_id=key)),
        "El equipo tiene software instalado",
    )
    return update(db, row, checked.model_dump())


def checked_item(db, key, data):
    db.execute(text("BEGIN IMMEDIATE"))
    row = get(db, Item, key)
    require(
        data.expected is None or data.expected == row.quantity,
        "La cantidad cambió. Actualizá la ficha",
    )
    return row


def adjust(db, key, data, action):
    row = checked_item(db, key, data)
    amount = convert(data.quantity, data.unit, row.unit)
    result = {
        "increase": row.quantity + amount,
        "decrease": row.quantity - amount,
        "set": amount,
    }[action]
    require(
        row.tracking_type != "individual" or result == 1,
        "Un activo individual requiere cantidad uno",
    )
    require(
        result >= row.quantity - row.free_quantity, "Existencias libres insuficientes"
    )
    return update(db, row, {"quantity": convert(result, None, row.unit)})


def increase(db, key, data):
    return adjust(db, key, data, "increase")


def decrease(db, key, data):
    return adjust(db, key, data, "decrease")


def set_quantity(db, key, data):
    return adjust(db, key, data, "set")


def move(db, key, data):
    row = checked_item(db, key, data)
    require(data.location_id != row.location_id, "Seleccioná otra ubicación")
    if data.location_id:
        get(db, Location, data.location_id)
    amount = (
        convert(data.quantity, data.unit, row.unit) if data.quantity else row.quantity
    )
    require(amount <= row.quantity, "Cantidad insuficiente")
    fields = {k: getattr(row, k) for k in ItemCreate.model_fields}
    fields.update(location_id=data.location_id, quantity=amount)
    proposal = validated(ItemCreate, fields)
    if not data.independent and not data.merge_id:
        require(
            not candidates(db, proposal, True),
            "Hay coincidencias. Revisá el destino y elegí cómo continuar",
        )
    if data.merge_id:
        target = get(db, Item, data.merge_id)
        require(
            data.destination_expected is None
            or data.destination_expected == target.quantity,
            "Cambió el destino. Volvé a revisar",
        )
        require(
            not data.independent and compatible(target, proposal),
            "No se pueden combinar estas fichas",
        )
        require(amount <= row.free_quantity, "Hay componentes asignados")
        target.quantity = convert(target.quantity + amount, None, target.unit)
        row.quantity -= amount
    elif amount == row.quantity:
        row.location_id = data.location_id
        target = row
    else:
        require(
            row.tracking_type != "individual"
            and not row.serial_number
            and amount <= row.free_quantity,
            "No se puede dividir este recurso o tiene asignaciones",
        )
        target = Item(**proposal.model_dump())
        db.add(target)
        row.quantity -= amount
    db.flush()
    db.refresh(row)
    db.refresh(target)
    db.commit()
    from app.schemas import ItemRead

    return {
        "source": ItemRead.model_validate(row),
        "destination": ItemRead.model_validate(target),
    }


def software(db, key, data, editing=False):
    db.execute(text("BEGIN IMMEDIATE"))
    row = get(db, Software, key) if editing else Software(item_id=key)
    require(
        get(db, Item, row.item_id).tracking_type == "individual",
        "Elegí un equipo individual",
    )
    fields = validated(
        SoftwareCreate,
        {k: getattr(row, k) for k in SoftwareCreate.model_fields}
        | data.model_dump(exclude_unset=True),
    )
    for other in db.scalars(select(Software).filter_by(item_id=row.item_id)):
        if other.id != row.id and normalize(other.name) == normalize(fields.name):
            require(
                other.version
                and fields.version
                and normalize(other.version) != normalize(fields.version),
                "Instalación duplicada o versión desconocida",
            )
    return update(db, row, fields.model_dump())


def edges(db, key):
    return db.scalars(
        select(Relation).where(
            or_(Relation.source_item_id == key, Relation.target_item_id == key)
        )
    ).all()


def direction(edge):
    a, b = edge.source_item_id, edge.target_item_id
    return (b, a) if edge.relation_type == "contains" else (a, b)


def relation(db, data, key=None):
    db.execute(text("BEGIN IMMEDIATE"))
    row = get(db, Relation, key) if key else Relation()
    fields = validated(
        RelationCreate,
        {k: getattr(row, k) for k in RelationCreate.model_fields}
        | data.model_dump(exclude_unset=True),
    )
    child, parent = direction(fields)
    require(child != parent, "Un recurso no puede relacionarse consigo mismo")
    component = get(db, Item, child)
    get(db, Item, parent)
    linked = fields.relation_type == "connected_to"
    require(not linked or not fields.quantity, "Una conexión es descriptiva")
    graph = {}
    reserved = 0
    for edge in db.scalars(select(Relation).where(Relation.id != key)):
        a, b = direction(edge)
        if edge.relation_type == "connected_to":
            require(not linked or {a, b} != {child, parent}, "Conexión repetida")
        elif not linked:
            require((a, b) != (child, parent), "Composición repetida")
            graph.setdefault(a, set()).add(b)
            if a == child:
                reserved += edge.quantity or 0
    stack = [parent]
    seen = set()
    while stack:
        current = stack.pop()
        require(current != child, "La relación formaría un ciclo")
        if current not in seen:
            seen.add(current)
            stack.extend(graph.get(current, ()))
    if fields.quantity:
        require(
            reserved + convert(fields.quantity, None, component.unit)
            <= component.quantity,
            "Existencias libres insuficientes",
        )
    return update(db, row, fields.model_dump())


def delete_link(db, model, key):
    db.execute(text("BEGIN IMMEDIATE"))
    db.delete(get(db, model, key))
    db.commit()


def combine(db, key, data, expected=None):
    db.execute(text("BEGIN IMMEDIATE"))
    row = get(db, Item, key)
    require(
        expected is None or row.quantity == expected,
        "La cantidad cambió. Revisá la ficha",
    )
    require(compatible(row, data), "La ficha ya no coincide")
    return update(
        db, row, {"quantity": convert(row.quantity + data.quantity, None, row.unit)}
    )
