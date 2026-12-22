"""Operaciones exclusivas del operador de instalación."""

import argparse
from getpass import getpass

from sqlalchemy import delete, select, text
from sqlalchemy.orm import Session

from app.config import Settings
from app.database import connect
from app.models import Account, Login, Workspace
from app.services.identity import bootstrap, username
from app.services.provider import Provider


def secret(name):
    password = getpass(f"Contraseña nueva para {name}: ")
    if not 12 <= len(password) <= 128 or getpass("Repetí la contraseña: ") != password:
        raise SystemExit("Se requieren 12 a 128 caracteres y confirmación")
    return password


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("bootstrap", "reset", "demo"))
    parser.add_argument("--user")
    parser.add_argument("--space")
    parser.add_argument("--project", required=True)
    args = parser.parse_args()
    cfg = Settings()
    if args.project != cfg.supabase_url:
        raise SystemExit("Proyecto inesperado")
    provider = Provider(cfg)
    with Session(connect(cfg, True)) as db, db.begin():
        db.execute(text("select pg_advisory_xact_lock(70300)"))
        if args.action == "demo":
            from scripts.demo import demo

            if cfg.mode not in ("demo", "test"):
                raise SystemExit("Se requiere entorno demo aislado")
            demo(db, provider, secret)
            return
        if not args.user:
            raise SystemExit("Falta --user")
        name = username(args.user)
        if args.action == "bootstrap":
            if not args.space or db.scalar(select(Workspace.id)):
                raise SystemExit("Se requiere instalación vacía y --space")
            bootstrap(db, provider, args.space, name, secret(name))
        else:
            password = secret(name)
            db.execute(
                text("select pg_advisory_xact_lock(hashtextextended(:name,77))"),
                {"name": name},
            )
            user = db.scalar(select(Account).filter_by(username=name).with_for_update())
            if not user:
                raise SystemExit("Cuenta inexistente")
            db.execute(delete(Login).where(Login.account_id == user.id))
            user.must_change = True
            provider.reset(user.id, password)


if __name__ == "__main__":
    try:
        main()
    except Exception:  # noqa: BLE001 - no exponer datos en errores de consola
        raise SystemExit(
            "Falló la operación. Revisá el destino y conciliá Auth antes de reintentar."
        ) from None
