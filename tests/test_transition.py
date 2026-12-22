import sqlite3
from uuid import uuid4

import pytest
from sqlalchemy import select, text
from sqlalchemy.orm import Session

from app.models import Workspace
from scripts.demo import demo
from scripts.migrate_local import migrate, target


def test_import(c, tmp_path):
    state = c.app.state
    path = tmp_path / "fixture.db"
    with sqlite3.connect(path) as conn:
        conn.executescript("""
        create table alembic_version(version_num text);
        insert into alembic_version values('guard_relations');
        create table categories(id text,name text,slug text);
        create table locations(id text,name text);
        create table items(id text,name text,category_id text,tags text,specifications text);
        create table software_installations(id text,item_id text,name text);
        create table item_relations(id text);
        create table attachments(id text);
        """)
        k = uuid4().hex
        item = uuid4().hex
        conn.execute("insert into categories values(?,?,?)", (k, "Demo", "demo"))
        conn.execute("insert into items values(?,?,?,?,?)", (item, "PC", k, "[]", "{}"))
        conn.execute(
            "insert into software_installations values(?,?,?)",
            (uuid4().hex, item, "Linux"),
        )
    conn.close()
    before = path.read_bytes()
    for apply in (False, True):
        with Session(state.engine) as db:
            if not apply:
                db.connection().exec_driver_sql("SET TRANSACTION READ ONLY")
            target(db, state.space, "A", "admin_a", apply)
            assert migrate(db, path, apply) == 1
            db.commit()
    with Session(state.engine) as db:
        target(db, state.space, "A", "admin_a", True)
        with pytest.raises(ValueError):
            migrate(db, path, True)
    assert path.read_bytes() == before
    assert len(c.get("/api/movements?operation=import").json()) == 3


def test_demo(empty):
    state = empty.state
    with Session(state.admin) as db:
        for _ in range(2):
            demo(db, state.provider, lambda _: state.password)
        assert len(db.scalars(select(Workspace)).all()) == 2
        assert db.scalar(text("select count(*) from items")) == 20
        assert (
            db.scalar(
                text("select count(*) from inventory_movements where operation!='seed'")
            )
            == 0
        )
