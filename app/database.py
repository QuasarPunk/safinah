from uuid import UUID, uuid4

from fastapi import HTTPException, Request
from sqlalchemy import create_engine, event, select, text
from sqlalchemy.orm import Session

from app.models import Membership, Operation


def connect(settings, admin=False):
    url = settings.migration_url if admin else settings.database_url
    if not url:
        raise ValueError("Falta URL de migración")
    engine = create_engine(
        url,
        hide_parameters=True,
        pool_size=4,
        max_overflow=1,
        pool_timeout=10,
        pool_pre_ping=True,
        connect_args={"connect_timeout": 8, "prepare_threshold": None},
    )

    @event.listens_for(engine, "connect")
    def setup(conn, _):
        conn.autocommit = True
        try:
            conn.execute("SET search_path TO safinah")
            conn.execute("SET TIME ZONE 'UTC'")
            conn.execute("SET statement_timeout='15s'")
            conn.execute("SET lock_timeout='8s'")
            if (
                not admin
                and not conn.execute(
                    "SELECT current_user='safinah_runtime' AND row_security_active('items') AND NOT has_table_privilege('items','DELETE')"
                ).fetchone()[0]
            ):
                raise RuntimeError("Rol de aplicación inválido")
        finally:
            conn.autocommit = False

    return engine


def normalize(value):
    return " ".join(str(value if value is not None else "").lower().split())


def context(db, actor, space, write=False, kind="edit", token=None):
    db.execute(
        text(
            "select set_config('app.actor',:a,true),set_config('app.space',:w,true),set_config('app.kind',:k,true),set_config('app.op',:o,true)"
        ),
        {"a": str(actor), "w": str(space or ""), "k": kind, "o": str(token or uuid4())},
    )
    if write and not db.scalar(text("SELECT lock_workspace()")):
        raise HTTPException(403, "Espacio no autorizado")
    member = db.scalar(
        select(Membership).filter_by(workspace_id=space, account_id=actor, active=True)
    )
    if not member:
        raise HTTPException(403, "Espacio no autorizado")
    db.info.update(actor=actor, space=space, role=member.role)
    if token:
        db.add(Operation(actor=actor, token=token))
        db.flush()
    return member


def session(request: Request):
    from app.services.identity import identify

    with Session(request.app.state.engine, expire_on_commit=False) as db:
        user, login = identify(db, request)
        if user.must_change:
            raise HTTPException(403, "Cambiá tu contraseña")
        if request.headers.get("x-space") and request.headers["x-space"] != str(
            login.workspace_id
        ):
            raise HTTPException(403, "Cambió el espacio activo")
        write = request.method not in ("GET", "HEAD")
        token = None
        if write:
            try:
                token = UUID(request.headers.get("idempotency-key", ""))
            except ValueError:
                raise HTTPException(400, "Falta identificador de operación") from None
        context(
            db,
            user.id,
            login.workspace_id,
            write,
            request.scope["endpoint"].__name__,
            token,
        )
        yield db
        db.commit()
