from fastapi import Request
from sqlalchemy import URL, create_engine, event
from sqlalchemy.orm import Session


def connect(settings):
    settings.database.parent.mkdir(parents=True, exist_ok=True)
    engine = create_engine(
        URL.create("sqlite", database=str(settings.database)),
        connect_args={"check_same_thread": False},
    )

    @event.listens_for(engine, "connect")
    def enable(connection, _):
        connection.create_function("normalized", 1, normalize, deterministic=True)
        connection.execute("PRAGMA foreign_keys=ON")
        connection.execute("PRAGMA busy_timeout=5000")

    return engine


def session(request: Request):
    with Session(request.app.state.engine, expire_on_commit=False) as db:
        yield db


def normalize(value):
    return " ".join(str(value if value is not None else "").casefold().split())
