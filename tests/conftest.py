import os
import secrets
import socket
import subprocess
from pathlib import Path
from uuid import uuid4

import psycopg
import pytest
from alembic.config import Config
from fastapi import HTTPException
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from alembic import command
from app.config import Settings
from app.database import connect, context
from app.main import create_app
from app.services.identity import bootstrap
from scripts.seed import seed


@pytest.fixture(scope="session")
def cluster(tmp_path_factory):
    root = tmp_path_factory.mktemp("postgres")
    pg = Path(
        os.environ.get(
            "PG_BIN", ".venv/pg/node_modules/@embedded-postgres/windows-x64/native/bin"
        )
    ).resolve()
    password = secrets.token_hex(20)
    pw = root / "pw"
    pw.write_text(password)
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    data = root / "db"
    subprocess.run(
        [
            pg / "initdb",
            "-D",
            data,
            "-U",
            "postgres",
            "-A",
            "scram-sha-256",
            "--pwfile",
            pw,
            "-E",
            "UTF8",
            "--locale=C",
            "--no-sync",
        ],
        check=True,
    )
    pw.unlink()
    subprocess.run(
        [
            pg / "pg_ctl",
            "-D",
            data,
            "-l",
            root / "log",
            "-o",
            f"-h 127.0.0.1 -p {port} -F",
            "-w",
            "start",
        ],
        check=True,
    )
    try:
        with psycopg.connect(
            host="127.0.0.1",
            user="postgres",
            password=password,
            port=port,
            autocommit=True,
        ) as conn:
            conn.execute(
                "CREATE ROLE safinah_runtime LOGIN PASSWORD '" + password + "'"
            )
            yield conn, port, password
    finally:
        subprocess.run(
            [pg / "pg_ctl", "-D", data, "-m", "fast", "-w", "stop"], check=True
        )


class Fake:
    def __init__(self):
        self.users = {}
        self.objects = {}

    def create(self, alias, password):
        key = uuid4()
        self.users[alias] = (key, password)
        return key

    def reset(self, key, password):
        alias = next(a for a, v in self.users.items() if v[0] == key)
        self.users[alias] = (key, password)

    def authenticate(self, alias, password):
        if alias not in self.users or self.users[alias][1] != password:
            raise HTTPException(401, "Credenciales inválidas")
        return self.users[alias][0]

    def storage(self, method, path, **kwargs):
        if method == "POST":
            self.objects[path] = kwargs["content"]
        elif path not in self.objects:
            raise HTTPException(502, "Ausente")
        elif method == "DELETE":
            del self.objects[path]
        else:
            return self.objects[path]


def headers(request):
    request.headers.setdefault("idempotency-key", str(uuid4()))


def client(app):
    c = TestClient(app, headers={"origin": app.state.settings.origin, "x-safinah": "1"})
    c.event_hooks["request"].append(headers)
    return c


def enter(c, name, password, space):
    assert (
        c.post("/api/login", json={"username": name, "password": password}).status_code
        == 200
    )
    if c.get("/api/spaces").json().get("change"):
        assert c.post("/api/spaces/" + str(space)).status_code == 403
        new = secrets.token_urlsafe()
        assert c.post(
            "/api/password", json={"current": password, "password": new}
        ).is_success
        assert c.post("/api/login", json={"username": name, "password": new}).is_success
    assert c.post("/api/spaces/" + str(space)).status_code == 200


@pytest.fixture
def empty(cluster):
    conn, port, password = cluster
    name = "test_" + uuid4().hex
    conn.execute("CREATE DATABASE " + name)

    def url(role):
        return f"postgresql+psycopg://{role}:{password}@127.0.0.1:{port}/{name}"

    settings = Settings(
        _env_file=None,
        mode="test",
        origin="http://testserver",
        database_url=url("safinah_runtime"),
        migration_url=url("postgres"),
        supabase_url="https://test.invalid",
        public_key="test",
        service_key="fake",
        bucket="test",
        max_bytes=4096,
        max_side=32,
    )
    cfg = Config("alembic.ini")
    cfg.attributes["settings"] = settings
    command.upgrade(cfg, "head")
    app = create_app(settings)
    state = app.state
    state.cfg = cfg
    state.provider = Fake()
    state.admin = connect(settings, True)
    state.password = secrets.token_urlsafe()
    yield app
    state.engine.dispose()
    state.admin.dispose()


@pytest.fixture
def c(empty):
    app = empty
    state = app.state
    with Session(state.admin) as db:
        user, space = bootstrap(db, state.provider, "A", "admin_a", state.password)
        state.actor = user.id
        state.space = space.id
        seed(db)
        db.commit()
    with client(app) as http:
        enter(http, "admin_a", state.password, state.space)
        yield http


def scoped(c, db):
    state = c.app.state
    context(db, state.actor, state.space, True)
