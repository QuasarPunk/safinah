import pytest
from alembic.config import Config
from alembic.runtime.migration import MigrationContext
from sqlalchemy import select
from sqlalchemy.orm import Session

from alembic import command
from app.config import ROOT, Settings
from app.database import connect
from app.models import Category, Item

pytestmark = pytest.mark.skip(
    reason="Histórico v0.2.0, requiere entorno SQLite y escritorio de esa revisión"
)


@pytest.fixture
def desktop(tmp_path, monkeypatch):
    from app.desktop import application

    monkeypatch.chdir(ROOT)
    settings = Settings(
        database=tmp_path / "temp.db", uploads=tmp_path / "photos", _env_file=None
    )
    return application, settings


def test_initialize(desktop, monkeypatch):
    app, settings = desktop
    monkeypatch.setattr(app, "message", lambda *args: False)
    assert not app.prepare(settings)
    assert not settings.database.exists()
    monkeypatch.setattr(app, "message", lambda *args: True)
    assert app.prepare(settings)
    monkeypatch.setattr(app, "message", lambda *args: False)
    assert app.prepare(settings)
    engine = connect(settings)
    with Session(engine) as db:
        assert len(db.scalars(select(Category)).all()) == 13
        assert not db.scalar(select(Item))
    engine.dispose()


def test_upgrade_requires_consent(desktop, monkeypatch):
    app, settings = desktop
    config = Config("alembic.ini")
    config.attributes["settings"] = settings
    command.upgrade(config, "c30a5b40e959")
    monkeypatch.setattr(app, "message", lambda *args: False)
    assert not app.prepare(settings)
    engine = connect(settings)
    with engine.connect() as conn:
        assert MigrationContext.configure(conn).get_current_revision() == "c30a5b40e959"
    engine.dispose()
    monkeypatch.setattr(app, "message", lambda *args: True)
    assert app.prepare(settings)


def test_lock(desktop):
    app, settings = desktop
    with app.single_instance(settings.database.parent) as first:
        assert first
        with app.single_instance(settings.database.parent) as second:
            assert not second
    with app.single_instance(settings.database.parent) as reopened:
        assert reopened


def test_paths(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    settings = Settings(
        database="data/temp.db", uploads="data/testphotos", _env_file=None
    )
    assert settings.database == ROOT / "data/temp.db"
    assert settings.uploads == ROOT / "data/testphotos"
    with pytest.raises(ValueError):
        Settings(database="app/static/temp.db", uploads="data/photos", _env_file=None)
