from datetime import date, datetime, time, timedelta, timezone
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, HTTPException, Query, Request, Response
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import delete, select, text
from sqlalchemy.orm import Session

from app.database import context
from app.models import Account, Login, Membership, Movement, Workspace
from app.routes.api import DB
from app.services.identity import identify, login, manage, verify

router = APIRouter(prefix="/api")


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid", hide_input_in_errors=True)


class Credentials(Input):
    username: str = Field(max_length=64)
    password: str = Field(max_length=128)


class Change(Input):
    current: str = Field(max_length=128)
    password: str = Field(min_length=12, max_length=128)


class Member(Input):
    username: str = Field(max_length=32)
    role: Literal["admin", "member"] = "member"
    action: Literal["create", "link", "revoke", "role", "reset"]
    password: str = Field(default="", max_length=128)


@router.post("/login")
def sign_in(request: Request, response: Response, data: Credentials):
    state = request.app.state
    with Session(state.engine) as db:
        token = login(db, state.provider, state.settings, data.username, data.password)
        response.set_cookie(
            "sid",
            token,
            httponly=True,
            secure=state.settings.origin.startswith("https:"),
            samesite="strict",
            max_age=state.settings.session_minutes * 60,
        )
        return {"ok": True}


@router.post("/logout")
def logout(request: Request, response: Response):
    with Session(request.app.state.engine) as db:
        _, row = identify(db, request)
        db.delete(row)
        db.commit()
    response.delete_cookie("sid")
    return {"ok": True}


@router.post("/password")
def password(request: Request, data: Change):
    state = request.app.state
    with Session(state.engine, expire_on_commit=False) as db:
        user, _ = identify(db, request)
        if data.current == data.password:
            raise HTTPException(422, "Elegí una contraseña diferente")
        verify(db, state.provider, user.username, data.current)
        identify(db, request)
        db.execute(delete(Login).where(Login.account_id == user.id))
        user.must_change = False
        state.provider.reset(user.id, data.password)
        db.commit()
        return {"ok": True}


@router.get("/spaces")
def spaces(request: Request):
    with Session(request.app.state.engine) as db:
        user, login = identify(db, request)
        if user.must_change:
            return {"change": True, "username": user.username, "spaces": []}
        db.execute(
            text("select set_config('app.actor',:actor,true)"), {"actor": str(user.id)}
        )
        return {
            "username": user.username,
            "current": login.workspace_id,
            "spaces": [
                {"id": w.id, "name": w.name, "role": m.role}
                for w, m in db.execute(
                    select(Workspace, Membership)
                    .join(Membership)
                    .filter(Membership.account_id == user.id, Membership.active)
                )
            ],
        }


@router.post("/spaces/{key}")
def choose(request: Request, key: UUID):
    with Session(request.app.state.engine) as db:
        user, row = identify(db, request)
        if user.must_change:
            raise HTTPException(403, "Cambiá tu contraseña")
        context(db, user.id, key)
        row.workspace_id = key
        db.commit()
        return {"ok": True}


@router.get("/members")
def members(db: DB):
    if db.info["role"] != "admin":
        raise HTTPException(403, "Solo administradores")
    return [
        {"username": a.username, "role": m.role}
        for m, a in db.execute(
            select(Membership, Account)
            .join(Account)
            .where(Membership.workspace_id == db.info["space"], Membership.active)
        )
    ]


@router.post("/members")
def change(db: DB, request: Request, data: Member):
    manage(
        db,
        request.app.state.provider,
        data.username,
        data.role,
        data.action,
        data.password,
    )
    return {"ok": True}


@router.get("/movements")
def movements(
    db: DB,
    actor: str = "",
    operation: str = "",
    day: date | None = None,
    page: int = Query(0, ge=0, le=100000),
):
    q = select(Movement)
    if actor:
        q = q.where(Movement.username == actor.lower())
    if operation:
        q = q.where(Movement.operation == operation)
    if day:
        start = datetime.combine(day, time(), tzinfo=timezone(timedelta(hours=-3)))
        q = q.where(
            Movement.occurred >= start, Movement.occurred < start + timedelta(days=1)
        )
    return db.scalars(
        q.order_by(Movement.occurred.desc(), Movement.id).offset(page * 25).limit(25)
    ).all()
