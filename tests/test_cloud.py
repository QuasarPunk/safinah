from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4

import pytest
from conftest import client, enter, scoped
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.orm import Session
from test_inventory import create, payload, photo

from alembic import command
from app.services.identity import bootstrap


def test_schema(c):
    state = c.app.state
    command.upgrade(state.cfg, "head")
    command.check(state.cfg)
    print("OpenAPI", sum(map(len, c.app.openapi()["paths"].values())))
    with Session(state.engine) as db:
        assert db.scalar(text("select current_user")) == "safinah_runtime"
        assert db.scalar(text("select count(*) from categories")) == 0
        scoped(c, db)
        assert db.scalar(text("select count(*) from categories")) == 13
        db.commit()
        assert db.scalar(text("select count(*) from categories")) == 0
        for table in ("items", "inventory_movements"):
            with pytest.raises(DBAPIError):
                db.execute(text("delete from " + table))
            db.rollback()


def test_isolation(c):
    state = c.app.state
    a = create(c, name="private")
    aid = a.split("/")[-1]
    cat = payload(c)["category_id"]
    attachment = "/api/attachments/" + photo(c, a).json()["id"]
    with Session(state.admin) as db:
        _, b = bootstrap(db, state.provider, "B", "admin_b", state.password)
        bid = b.id
        db.commit()
    with client(c.app) as other:
        assert other.get(a).status_code == 401
        enter(other, "admin_b", state.password, bid)
        assert other.post("/api/spaces/" + str(state.space)).status_code == 403
        assert not other.get("/api/items?name=private").json()
        assert other.get(a).status_code == 404
        assert other.patch(a, json={"name": "other"}).status_code == 404
        assert other.get(attachment + "/content").status_code == 404
        assert other.delete(attachment).status_code == 404
        assert other.post(
            "/api/items", json={"name": "x", "category_id": cat}
        ).status_code in (404, 409)
        assert (
            other.post(
                "/api/relations",
                json={
                    "source_item_id": aid,
                    "target_item_id": create(other).split("/")[-1],
                    "relation_type": "contains",
                },
            ).status_code
            == 404
        )
        assert other.post(
            "/api/members", json={"action": "link", "username": "admin_a"}
        ).is_success
        assert (
            other.post(
                "/api/members",
                json={
                    "action": "link",
                    "username": "admin_a",
                    "password": state.password,
                },
            ).status_code
            == 422
        )
        assert (
            other.post(
                "/api/members",
                json={
                    "action": "reset",
                    "username": "admin_a",
                    "password": str(uuid4()),
                },
            ).status_code
            == 403
        )
        assert c.post("/api/spaces/" + str(bid)).is_success
        assert c.get("/api/members").status_code == 403
        assert c.get(a).status_code == 404
        assert c.post("/api/spaces/" + str(state.space)).is_success
        assert c.get(a).is_success


def test_revocation(c):
    state = c.app.state
    data = {"username": "guest", "action": "create", "password": state.password}
    assert c.post("/api/members", json=data).is_success
    with client(c.app) as other:
        enter(other, "guest", state.password, state.space)
        temporary = str(uuid4())
        assert c.post(
            "/api/members",
            json={"action": "reset", "username": "guest", "password": temporary},
        ).is_success
        assert other.get("/api/items").status_code == 401
        enter(other, "guest", temporary, state.space)
        assert other.get("/administracion").status_code == 403
        assert other.post("/api/members", json=data).status_code == 403
        create(other)
        assert c.get("/api/movements?actor=guest").json()[0]["username"] == "guest"
        assert c.post(
            "/api/members", json={"username": "guest", "action": "revoke"}
        ).is_success
        assert other.get("/api/items").status_code == 403
        assert other.post("/api/items", json=payload(c)).status_code == 403


def test_last_admin(c):
    state = c.app.state
    assert c.post(
        "/api/members",
        json={
            "username": "second",
            "role": "admin",
            "action": "create",
            "password": state.password,
        },
    ).is_success
    with client(c.app) as other:
        enter(other, "second", state.password, state.space)
    with ThreadPoolExecutor(2) as pool:
        codes = list(
            pool.map(
                lambda name: (
                    c.post(
                        "/api/members", json={"action": "revoke", "username": name}
                    ).status_code
                ),
                ["second", "admin_a"],
            )
        )
    assert sorted(codes) in ([200, 409], [200, 403])
    with Session(state.admin) as db:
        assert (
            db.scalar(
                text("select count(*) from memberships where active and role='admin'")
            )
            == 1
        )


def test_session(c):
    state = c.app.state
    assert c.post("/api/logout", headers={"x-safinah": "0"}).status_code == 403
    assert c.post("/api/logout").is_success
    for path in [
        "/api/categories",
        "/api/locations",
        "/api/items",
        "/api/templates",
        "/api/movements",
        "/api/members",
        "/api/attachments/" + str(uuid4()) + "/content",
    ]:
        assert c.get(path).status_code == 401
    assert c.post("/api/items", json={}).status_code == 401
    assert c.post("/api/signup").status_code == 401
    assert "/api/signup" not in c.app.openapi()["paths"]
    enter(c, "admin_a", state.password, state.space)
    new = str(uuid4())
    assert c.post(
        "/api/password", json={"current": state.password, "password": new}
    ).is_success
    assert c.get("/api/items").status_code == 401
    enter(c, "admin_a", new, state.space)
    with Session(state.admin) as db:
        db.execute(text("update sessions set expires=now()"))
        db.commit()
    assert c.get("/api/items").status_code == 401
    for i in range(9):
        result = c.post("/api/login", json={"username": "missing", "password": new})
        assert result.status_code == (401 if i < 8 else 429)
        assert new not in result.text


def test_atomic(c):
    state = c.app.state
    path = create(c, tracking_type="stock")
    key = {"idempotency-key": str(uuid4())}
    for expected in (200, 409):
        assert (
            c.post(
                path + "/stock/decrease", headers=key, json={"quantity": 1}
            ).status_code
            == expected
        )
    event = c.get("/api/movements?operation=decrease").json()[0]
    assert event["changes"]["agotado"] and event["username"] == "admin_a"
    with state.admin.begin() as db:
        db.execute(
            text("ALTER TABLE inventory_movements ADD CHECK (operation!='increase')")
        )
    assert c.post(path + "/stock/increase", json={"quantity": 1}).status_code == 409
    assert not c.get(path).json()["available"]


def test_assignment_race(c):
    a = create(c, tracking_type="stock").split("/")[-1]
    targets = [create(c).split("/")[-1] for _ in range(2)]
    with ThreadPoolExecutor(2) as pool:
        codes = list(
            pool.map(
                lambda b: (
                    c.post(
                        "/api/relations",
                        json={
                            "source_item_id": a,
                            "target_item_id": b,
                            "relation_type": "component_of",
                            "quantity": 1,
                        },
                    ).status_code
                ),
                targets,
            )
        )
    assert sorted(codes) == [201, 409]


def test_spoof_and_failures(c, monkeypatch):
    state = c.app.state
    assert (
        c.post("/api/items", json=payload(c) | {"actor": str(uuid4())}).status_code
        == 422
    )
    assert (
        c.post(
            "/api/items", json=payload(c) | {"workspace_id": str(uuid4())}
        ).status_code
        == 422
    )
    assert c.get("/api/movements").status_code == 200
    for path in ("/api/spaces", "/api/members", "/api/movements", "/inventario"):
        body = c.get(path).text
        assert "@example.invalid" not in body and state.password not in body
    assert c.patch("/api/movements", json={}).status_code == 405
    path = create(c)

    def failure(*args, **kwargs):
        raise OSError

    monkeypatch.setattr(state.provider, "storage", failure)
    assert photo(c, path).status_code == 500
    assert c.get(path + "/attachments").json() == []
    assert c.get("/api/templates").status_code == 200
    assert c.get("/openapi.json").status_code == 404


def test_private_endpoints(c):
    with client(c.app) as guest:
        for path, methods in c.app.openapi()["paths"].items():
            if path in ("/api/health", "/api/login"):
                continue
            url = path.replace("{id}", str(uuid4())).replace("{key}", str(uuid4()))
            for method in methods:
                assert guest.request(method, url).status_code == 401, (path, method)
