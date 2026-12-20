from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal

from sqlalchemy.orm import Session
from test_inventory import c as c  # noqa: PLC0414 - pytest fixture
from test_inventory import create, payload, photo

from app.models import Attachment
from app.services.images import inspect_photos


def post(c, path, **data):
    result = c.post(path, json=data)
    assert result.is_success, result.text
    return result.json()


def test_decimal(c):
    path = create(c, tracking_type="consumable", unit="kg", quantity=0)
    for _ in range(10):
        post(c, path + "/stock/increase", quantity="0.1", unit="g")
    assert Decimal(c.get(path).json()["quantity"]) == Decimal(".001")
    post(c, path + "/stock/decrease", quantity=1, unit="g")
    assert not c.get(path).json()["available"]
    assert post(c, path + "/stock/set", quantity=2)["available"]
    for body in [
        {"quantity": 3},
        {"quantity": -1},
        {"quantity": 1, "unit": "m"},
        {"quantity": ".000001", "unit": "g"},
        {"quantity": 1, "expected": 4},
    ]:
        assert c.post(path + "/stock/decrease", json=body).is_error


def test_discrete(c):
    for unit in ("unit", "pieza", "rollo"):
        path = create(c, unit=unit, tracking_type="stock")
        assert (
            c.post(path + "/stock/increase", json={"quantity": ".5"}).status_code == 422
        )
    assert c.post(create(c) + "/stock/set", json={"quantity": 0}).is_error
    assert c.post("/api/items", json=payload(c) | {"unit": "GB"}).is_error


def test_concurrent(c):
    path = create(c, tracking_type="stock")
    with ThreadPoolExecutor(6) as pool:
        list(
            pool.map(lambda _: post(c, path + "/stock/increase", quantity=1), range(18))
        )
    assert Decimal(c.get(path).json()["quantity"]) == 19


def test_move(c):
    loc = post(c, "/api/locations", name="Interior")["id"]
    body = {"location_id": loc}
    path = create(c, tracking_type="stock", quantity=10)
    dest = post(c, path + "/move", **body, quantity=3)["destination"]
    assert dest["specifications"] == payload(c)["specifications"]
    assert c.post(path + "/move", json=body).status_code == 409
    result = post(c, path + "/move", **body, merge_id=dest["id"], quantity=2)
    assert sum(Decimal(r["quantity"]) for r in result.values()) == 10
    assert Decimal(result["source"]["quantity"]) == 5
    result = post(c, path + "/move", **body, independent=True)
    assert result["source"]["location_id"] == loc
    assert result["destination"]["id"] == result["source"]["id"]
    device = create(c)
    post(c, device + "/move", **body, independent=True)
    assert c.get(device).json()["location_id"] == loc


def test_matches(c):
    path = create(c, name="  Sensor  ", tracking_type="stock")
    data = payload(c) | {"name": "SENSOR", "tracking_type": "stock"}
    assert post(c, "/api/matches", **data)[0]["compatible"]
    assert Decimal(post(c, path + "/combine", **data)["quantity"]) == 2
    assert c.post(path + "/combine", json=data | {"serial_number": "123"}).is_error


def test_software(c):
    path = create(c)
    data = {"name": "Premiere Pro", "version": "2024"}
    item = post(c, path + "/software", **data)
    assert c.post(path + "/software", json=data).status_code == 409
    post(c, path + "/software", name="Premiere Pro", version="2025")
    url = "/api/software/" + item["id"]
    assert c.patch(url, json={"vendor": "Adobe"}).json()["vendor"] == "Adobe"
    assert len(c.get(path + "/software").json()) == 2
    query = "/api/items?software=premiere&version=2024"
    assert len(c.get(query).json()) == 1
    assert c.delete(url).status_code == 204
    assert not c.get(query).json()


def test_relations(c):
    a = create(c, tracking_type="stock", quantity=3)
    b = create(c)
    d = create(c)

    def edge(x, y, kind="installed_in", **kw):
        return c.post(
            "/api/relations",
            json={
                "source_item_id": x.split("/")[-1],
                "target_item_id": y.split("/")[-1],
                "relation_type": kind,
                **kw,
            },
        )

    assert edge(a, a).is_error
    edge_id = edge(a, b, quantity=3).json()["id"]
    assert not c.get(a).json()["available"]
    assert edge(b, a, "contains").is_error
    assert edge(a, d, quantity=1).is_error
    assert edge(b, d).is_success
    assert edge(d, a).is_error
    assert edge(d, a, "connected_to").is_success
    assert edge(a, d, "connected_to").is_error
    assert c.post(a + "/stock/decrease", json={"quantity": 1}).is_error
    assert c.patch(a, json={"quantity": 1}).is_error
    url = "/api/relations/" + edge_id
    assert c.patch(url, json={"quantity": 2}).is_success
    assert Decimal(c.get(a).json()["free_quantity"]) == 1
    assert len(c.get(a + "/relations").json()) == 2
    assert c.delete(url).status_code == 204
    assert Decimal(c.get(a).json()["free_quantity"]) == 3
    assert c.delete(b).is_success
    assert c.get(a).is_success


def test_templates_and_search(c):
    assert len(c.get("/api/templates").json()) == 14
    parent = payload(c)["category_id"]
    cat = post(
        c,
        "/api/categories",
        name="Banco",
        parent_id=parent,
        slug="banco",
        attribute_schema={"cores": {"label": "Núcleos", "type": "integer"}},
    )
    loc = post(c, "/api/locations", name="Sala")
    child = post(c, "/api/locations", name="Mesa", parent_id=loc["id"])
    path = create(
        c,
        category_id=cat["id"],
        location_id=child["id"],
        brand="Árbol",
        model="ABC",
        tags=["PC"],
        specifications={"cores": 8, "custom": True},
    )
    assert c.patch(path, json={"specifications": {"cores": "8"}}).status_code == 422
    params = {
        "descendants": True,
        "category_id": parent,
        "location_id": loc["id"],
        "brand": "ár",
        "model": "bc",
        "attribute": "cores",
        "tag": "pc",
    }
    assert len(c.get("/api/items", params=params).json()) == 1
    assert not c.get("/api/items", params=params | {"descendants": False}).json()
    assert c.patch(path, json={"category_id": parent}).json()["specifications"][
        "custom"
    ]


def test_photos(c):
    path = create(c)
    for _ in range(3):
        photo(c, path)
    settings = c.app.state.settings
    with Session(c.app.state.engine) as db:
        assert not inspect_photos(db, settings)
        a, b, d = db.query(Attachment).all()
        (settings.uploads / a.relative_path).unlink()
        (settings.uploads / b.relative_path).write_bytes(b"bad")
        d.relative_path = "../invalid"
        db.commit()
        assert {kind for kind, key in inspect_photos(db, settings)} == {
            "Referencia inválida",
            "Ausente",
            "Corrupta",
            "Sin referencia",
        }
        assert len(list(settings.uploads.iterdir())) == 2


def test_origin(c):
    assert c.get("/api/health", headers={"Host": "example.org"}).status_code == 403
    assert (
        c.post(
            "/api/items", headers={"Origin": "https://example.org"}, json=payload(c)
        ).status_code
        == 403
    )


def test_restore_files_on_failure(c, monkeypatch):
    path = create(c)
    photo(c, path)
    photo(c, path)
    folder = c.app.state.settings.uploads
    before = {p.name: p.read_bytes() for p in folder.iterdir()}
    from pathlib import Path

    replace = Path.replace

    def fail_second(self, target):
        if self.parent == folder and len(list(folder.glob("*.png"))) == 1:
            raise OSError("Simulated error")
        return replace(self, target)

    monkeypatch.setattr(Path, "replace", fail_second)
    assert c.delete(path).status_code == 500
    assert {p.name: p.read_bytes() for p in folder.iterdir()} == before
    assert len(c.get(path + "/attachments").json()) == 2
