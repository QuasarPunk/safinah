import hashlib
import re
import secrets
from datetime import UTC, datetime, timedelta
from uuid import uuid4

from fastapi import HTTPException
from sqlalchemy import delete, func, select, text
from sqlalchemy.dialects.postgresql import insert

from app.database import context
from app.models import Account, Attempt, Login, Membership, Workspace


def digest(value):
    return hashlib.sha256(value.encode()).hexdigest()


def username(value):
    name = value.strip().lower()
    if not re.fullmatch("[a-z0-9_]{3,32}", name):
        raise HTTPException(422, "Usá de 3 a 32 letras ASCII, números o guion bajo")
    return name


def identify(db, request):
    pair = db.execute(
        select(Account, Login)
        .join(Login, Login.account_id == Account.id)
        .where(
            Login.digest == digest(request.cookies.get("sid", "")),
            Login.expires > func.now(),
            Account.active,
        )
    ).first()
    if not pair:
        raise HTTPException(401, "Iniciá sesión")
    return pair


def throttle(db, name):
    now = datetime.now(UTC)
    db.execute(delete(Attempt).where(Attempt.expires <= now))
    for bucket, limit in [("global", 120), (digest(name), 8)]:
        query = insert(Attempt).values(
            bucket=bucket, count=1, expires=now + timedelta(minutes=10)
        )
        count = db.scalar(
            query.on_conflict_do_update(
                index_elements=["bucket"], set_={"count": Attempt.count + 1}
            ).returning(Attempt.count)
        )
        if count > limit:
            raise HTTPException(429, "Esperá antes de volver a intentar")
    db.commit()


def verify(db, provider, name, password):
    name = name.strip().lower()
    throttle(db, name)
    db.execute(
        text("select pg_advisory_xact_lock(hashtextextended(:name,77))"), {"name": name}
    )
    user = db.scalar(select(Account).filter_by(username=name, active=True))
    result = provider.authenticate(
        user.alias if user else f"{uuid4().hex}@example.invalid", password
    )
    if not user or result != user.id:
        raise HTTPException(401, "Credenciales inválidas")
    return user


def login(db, provider, settings, name, password):
    user = verify(db, provider, name, password)
    token = secrets.token_urlsafe(32)
    db.execute(delete(Login).where(Login.expires <= func.now()))
    db.add(
        Login(
            account_id=user.id,
            digest=digest(token),
            expires=datetime.now(UTC) + timedelta(minutes=settings.session_minutes),
        )
    )
    db.commit()
    return token


def provision(db, provider, name, password, initial=False):
    name = username(name)
    if not 12 <= len(password) <= 128:
        raise HTTPException(422, "Usá entre 12 y 128 caracteres")
    db.execute(
        text("select pg_advisory_xact_lock(hashtextextended(:name,77))"), {"name": name}
    )
    if db.scalar(select(Account.id).filter_by(username=name)):
        raise HTTPException(409, "Nombre no disponible")
    alias = f"{uuid4().hex}@example.invalid"
    user = Account(
        must_change=initial,
        username=name,
        alias=alias,
        id=provider.create(alias, password),
    )
    db.add(user)
    db.flush()
    return user


def bootstrap(db, provider, title, name, password, kind="bootstrap"):
    from scripts.seed import seed

    space = Workspace(name=title)
    user = provision(db, provider, name, password)
    db.add(space)
    db.flush()
    db.add(Membership(workspace_id=space.id, account_id=user.id, role="admin"))
    db.flush()
    context(db, user.id, space.id, True, kind)
    seed(db)
    return user, space


def manage(db, provider, name, role, action, password):
    if db.info["role"] != "admin":
        raise HTTPException(403, "Solo administradores")
    if action == "create":
        user = provision(db, provider, name, password, True)
    else:
        if password and action != "reset":
            raise HTTPException(422, "Contraseña solo para altas y restablecimientos")
        db.execute(
            text("select pg_advisory_xact_lock(hashtextextended(:name,77))"),
            {"name": username(name)},
        )
        user = db.scalar(
            select(Account).filter_by(username=username(name), active=True)
        )
        if not user:
            raise HTTPException(404, "Cuenta no disponible")
    space = db.info["space"]
    member = db.scalar(
        select(Membership).filter_by(workspace_id=space, account_id=user.id)
    )
    if action == "reset":
        if not 12 <= len(password) <= 128:
            raise HTTPException(422, "Contraseña temporal inválida")
        if not db.scalar(text("select local_account(:target)"), {"target": user.id}):
            raise HTTPException(
                403, "Requiere intervención del operador de instalación"
            )
        user.must_change = True
        db.execute(delete(Login).where(Login.account_id == user.id))
        db.flush()
        provider.reset(user.id, password)
        return
    if action == "link" and user.must_change:
        raise HTTPException(409, "Cuenta aún no disponible")
    if action in ("create", "link"):
        if member and member.active:
            raise HTTPException(409, "Ya pertenece al espacio")
        if not member:
            member = Membership(workspace_id=space, account_id=user.id)
            db.add(member)
        member.active = True
    elif not member or not member.active:
        raise HTTPException(404, "Membresía inexistente")
    elif (
        member.role == "admin"
        and (action == "revoke" or role != "admin")
        and not db.scalar(
            select(Membership.id)
            .join(Account)
            .filter(
                Membership.workspace_id == space,
                Membership.account_id != user.id,
                Membership.active,
                Membership.role == "admin",
                Account.active,
                ~Account.must_change,
            )
        )
    ):
        raise HTTPException(409, "Se requiere otro administrador activo")
    if action == "revoke":
        member.active = False
    else:
        member.role = role
    db.flush()
