"""Read-only photo diagnostics, without logging file names."""

from collections import Counter

from sqlalchemy.orm import Session

from app.config import Settings
from app.database import connect
from app.services.images import inspect_photos

if __name__ == "__main__":
    settings = Settings()
    if not settings.database.is_file():
        raise SystemExit("Base inexistente")
    with Session(connect(settings)) as db:
        issues = inspect_photos(db, settings)
        print("Incidencias:", len(issues), dict(Counter(kind for kind, _ in issues)))
        for kind, key in issues:
            print(kind, key)
