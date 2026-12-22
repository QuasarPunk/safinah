"""Importación controlada de una copia SQLite v0.2 sin adjuntos."""

import argparse
import json
import sqlite3
from contextlib import closing
from graphlib import TopologicalSorter
from pathlib import Path
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import Settings
from app.database import connect, context
from app.models import Account, Category, Item, Location, Workspace
from app.schemas import CategoryCreate, ItemCreate, LocationCreate
from app.schemas.operations import RelationCreate, SoftwareCreate
from app.services.inventory import save
from app.services.operations import direction, relation, software
from app.services.templates import definitions, validate_specs
from app.units import convert


def target(db, space, title, actor, write):
    user = db.scalar(select(Account.id).filter_by(username=actor, active=True))
    if (
        not user
        or context(db, user, space, write, "import").role != "admin"
        or db.scalar(select(Workspace.name).filter_by(id=space)) != title
    ):
        raise ValueError("Destino o responsable inválido")


def source(path):
    with closing(
        sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)
    ) as conn:
        conn.row_factory = sqlite3.Row
        conn.execute("pragma query_only=on")
        conn.execute("pragma trusted_schema=off")
        conn.execute("begin")
        if (
            conn.execute("select version_num from alembic_version").fetchone()[0]
            != "guard_relations"
            or conn.execute("pragma foreign_key_check").fetchone()
        ):
            raise ValueError("Revisión o relaciones inválidas")
        if conn.execute("select 1 from attachments limit 1").fetchone():
            raise ValueError(
                "La migración de fotos está pendiente. No se importó nada."
            )
        result = {}
        for table in (
            "categories",
            "locations",
            "items",
            "software_installations",
            "item_relations",
        ):
            rows = {}
            for row in conn.execute("select * from " + table):
                values = dict(row)
                key = UUID(values.pop("id"))
                if key in rows:
                    raise ValueError("ID duplicado")
                for field in ("attribute_schema", "specifications", "tags"):
                    if values.get(field) is not None:
                        values[field] = json.loads(values[field])
                rows[key] = values
            result[table] = rows
        return result


def migrate(db, path, apply=False):
    if db.scalar(select(Item.id)) or db.scalar(select(Location.id)):
        raise ValueError("Destino ocupado")
    raw = source(path)
    maps = {}
    for model, schema in ((Category, CategoryCreate), (Location, LocationCreate)):
        rows = {k: schema(**v) for k, v in raw[model.__tablename__].items()}
        maps[model] = {}
        order = TopologicalSorter(
            {k: [v.parent_id] if v.parent_id else [] for k, v in rows.items()}
        )
        for k in order.static_order():
            data = rows[k]
            if data.parent_id:
                data.parent_id = maps[model][data.parent_id]
            existing = None
            if model is Category:
                definitions(data.attribute_schema)
                existing = db.scalar(select(Category).filter_by(slug=data.slug))
                if existing and any(
                    getattr(existing, f) != v for f, v in data.model_dump().items()
                ):
                    raise ValueError("Conflicto de categoría")
            maps[model][k] = (
                existing.id if existing else save(db, model, data).id if apply else k
            )
    items = {}
    ids = {}
    for k, row in raw["items"].items():
        item = ItemCreate(**row)
        validate_specs(CategoryCreate(**raw["categories"][item.category_id]), item)
        item.category_id = maps[Category][item.category_id]
        if item.location_id:
            item.location_id = maps[Location][item.location_id]
        items[k] = item
        ids[k] = save(db, Item, item).id if apply else k
    for row in raw["software_installations"].values():
        key = UUID(row.pop("item_id"))
        data = SoftwareCreate(**row)
        if items[key].tracking_type != "individual":
            raise ValueError("Equipo inválido")
        if apply:
            software(db, ids[key], data)
    graph = TopologicalSorter()
    assigned = {}
    for row in raw["item_relations"].values():
        edge = RelationCreate(**row)
        child, parent = direction(edge)
        if edge.relation_type != "connected_to":
            graph.add(child, parent)
        if edge.quantity:
            assigned[child] = assigned.get(child, 0) + convert(
                edge.quantity, None, items[child].unit
            )
            if (
                assigned[child] > items[child].quantity
                or edge.relation_type == "connected_to"
            ):
                raise ValueError("Asignación inválida")
        edge.source_item_id = ids[edge.source_item_id]
        edge.target_item_id = ids[edge.target_item_id]
        if apply:
            relation(db, edge)
    graph.prepare()
    return len(items)


def arguments(parser):
    parser.add_argument("--workspace", type=UUID, required=True)
    parser.add_argument("--title", required=True)
    parser.add_argument("--actor", required=True)
    parser.add_argument("--project", required=True)
    args = parser.parse_args()
    cfg = Settings()
    if cfg.mode == "production" or cfg.supabase_url != args.project:
        raise SystemExit("Destino no permitido")
    return args, cfg


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path)
    parser.add_argument("--apply", action="store_true")
    args, cfg = arguments(parser)
    with Session(connect(cfg)) as db:
        if not args.apply:
            db.connection().exec_driver_sql("SET TRANSACTION READ ONLY")
        if args.apply:
            from getpass import getpass

            from app.services.identity import verify
            from app.services.provider import Provider

            responsible = verify(
                db, Provider(cfg), args.actor, getpass("Contraseña del responsable: ")
            )
            if responsible.must_change:
                raise ValueError("Cambiá la contraseña inicial")
        target(db, args.workspace, args.title, args.actor, args.apply)
        count = migrate(db, args.source, args.apply)
        if args.apply:
            db.commit()
        print("Importación" if args.apply else "Previsualización", count)


if __name__ == "__main__":
    try:
        main()
    except Exception:  # noqa: BLE001 - no exponer datos en errores de consola
        raise SystemExit(
            "Importación cancelada. Comprobá versión, destino vacío, relaciones, atributos y ausencia de adjuntos."
        ) from None
