import argparse
from types import SimpleNamespace

from sqlalchemy.orm import Session

from app.database import connect
from app.services.images import inspect_photos
from app.services.provider import Provider
from scripts.migrate_local import arguments, target


def main():
    args, cfg = arguments(argparse.ArgumentParser())
    with Session(connect(cfg)) as db:
        db.connection().exec_driver_sql("SET TRANSACTION READ ONLY")
        target(db, args.workspace, args.title, args.actor, False)
        issues = inspect_photos(db, SimpleNamespace(provider=Provider(cfg)))
        print("Incidencias", len(issues))
        for reason, key in issues:
            print(reason, key)


if __name__ == "__main__":
    main()
