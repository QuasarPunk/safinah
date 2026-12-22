from io import BytesIO
from uuid import UUID

import pytest
from conftest import scoped
from fastapi.testclient import TestClient
from PIL import Image
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.main import create_app
from app.models import Attachment, ItemRelation, SoftwareInstallation


def payload(c):
    return {
        "name": "Sensor",
        "category_id": c.get("/api/categories").json()[0]["id"],
        "specifications": {"a": [2, None]},
    }


def create(c, **kwargs):
    response = c.post("/api/items", json=payload(c) | kwargs)
    assert response.status_code == 201, response.text
    return "/api/items/" + response.json()["id"]


def test_start(c):
    assert c.get("/api/health").json() == {"status": "ok"}
    assert len(c.get("/api/categories").json()) == 13
    assert c.get("/api/items").json() == []
    for url in [
        "/",
        "/inventario",
        "/categorias",
        "/ubicaciones",
    ]:
        assert c.get(url).status_code == 200


def test_update(c):
    path = create(c)
    assert c.patch(path, json={"quantity": 0}).status_code == 422
    assert c.patch(path, json={"name": "Nuevo"}).status_code == 200
    app = create_app(c.app.state.settings)
    with TestClient(app) as other:
        other.cookies.update(c.cookies)
        row = other.get(path).json()
        assert row["name"] == "Nuevo" and row["specifications"] == {"a": [2, None]}
    app.state.engine.dispose()
    assert c.delete(path).status_code == 405
    assert c.get(path).status_code == 200


@pytest.mark.parametrize(
    "kind,q", [("individual", 2), ("stock", -1), ("stock", 0.5), ("individual", 0)]
)
def test_quantity(c, kind, q):
    assert (
        c.post(
            "/api/items", json=payload(c) | {"tracking_type": kind, "quantity": q}
        ).status_code
        == 422
    )


def test_filter(c):
    loc = c.post("/api/locations", json={"name": "Banco"}).json()["id"]
    path = create(
        c, location_id=loc, tracking_type="consumable", unit="kg", quantity="0.125"
    )
    create(c)
    assert not c.patch(path, json={"quantity": 0}).json()["available"]
    params = {
        "name": "ENS",
        "available": "false",
        "location_id": loc,
        "category_id": payload(c)["category_id"],
        "operational_status": "unknown",
    }
    assert len(c.get("/api/items", params=params).json()) == 1
    assert not c.get("/api/items", params=params | {"offset": 1}).json()
    assert c.delete("/api/locations/" + loc).status_code == 409
    assert c.delete("/api/categories/" + params["category_id"]).status_code == 409


@pytest.mark.parametrize("resource", ["locations", "categories"])
def test_tree(c, resource):
    base = "/api/" + resource

    def add(name, parent=None):
        data = {"name": name, "parent_id": parent}
        if resource == "categories":
            data["slug"] = name
        return c.post(base, json=data).json()["id"]

    a = add("a")
    b = add("b", a)
    assert c.patch(base + "/" + a, json={"parent_id": b}).status_code == 409
    assert c.delete(base + "/" + a).status_code == 409
    for key in [b, a]:
        assert c.delete(base + "/" + key).status_code == 204


def photo(c, path, fmt="PNG", side=4):
    buf = BytesIO()
    Image.new("RGB", (side, side)).save(buf, fmt)
    return c.post(
        path + "/attachments", files={"file": ("../../test.jpg", buf.getvalue())}
    )


@pytest.mark.parametrize("fmt", ["JPEG", "PNG", "WEBP"])
def test_photo(c, fmt):
    path = create(c)
    result = photo(c, path, fmt)
    assert result.status_code == 201, result.text
    url = "/api/attachments/" + result.json()["id"]
    assert c.get(url + "/content").headers["content-type"] == "image/webp"
    assert c.delete(url).status_code == 204
    assert not c.app.state.provider.objects


def test_reject(c):
    path = create(c)
    for raw, status in [(b"<svg/>", 415), (b"x" * 5000, 413), (b"\xff\xd8", 415)]:
        assert (
            c.post(path + "/attachments", files={"file": ("test.png", raw)}).status_code
            == status
        )
    assert photo(c, path, side=40).status_code == 413


def test_dependencies(c):
    a, b = create(c), create(c)
    photo(c, a)
    key = UUID(a.split("/")[-1])
    with Session(c.app.state.engine) as db:
        scoped(c, db)
        db.add_all(
            [
                ItemRelation(
                    source_item_id=key,
                    target_item_id=UUID(b.split("/")[-1]),
                    relation_type="contains",
                ),
                SoftwareInstallation(item_id=key, name="Demo"),
            ]
        )
        db.commit()
        assert c.delete(a).status_code == 405
        scoped(c, db)
        for model in (ItemRelation, SoftwareInstallation, Attachment):
            assert db.scalar(select(model)) is not None
    assert c.get(b).status_code == 200
    assert c.app.state.provider.objects


def test_missing(c):
    path = create(c)
    photo(c, path)
    c.app.state.provider.objects.clear()
    key = c.get(path + "/attachments").json()[0]["id"]
    assert c.get("/api/attachments/" + key + "/content").status_code == 502
    assert c.delete(path).status_code == 405
    assert c.get(path).status_code == 200


def test_duplicates(c):
    data = payload(c)
    for changes, count in [
        ({}, 0),
        ({}, 1),
        ({"model": "X"}, 0),
        ({"specifications": {}}, 0),
        ({"condition": "new"}, 0),
    ]:
        result = c.post("/api/items", json=data | changes)
        assert result.headers["X-Possible-Matches"] == str(count)
    assert len(c.get("/api/items").json()) == 5


def test_inverse(c):
    from sqlalchemy.exc import IntegrityError

    a, b = [UUID(create(c).split("/")[-1]) for _ in range(2)]
    with Session(c.app.state.engine) as db:
        scoped(c, db)
        db.add(
            ItemRelation(
                source_item_id=a, target_item_id=b, relation_type="connected_to"
            )
        )
        db.commit()
        scoped(c, db)
        db.add(
            ItemRelation(
                source_item_id=b, target_item_id=a, relation_type="connected_to"
            )
        )
        with pytest.raises(IntegrityError):
            db.commit()
