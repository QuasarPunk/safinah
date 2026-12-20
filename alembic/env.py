from alembic import context
from app.config import Settings
from app.database import connect
from app.models import Base

engine = connect(context.config.attributes.get("settings") or Settings())
with engine.connect() as connection:
    context.configure(connection=connection, target_metadata=Base.metadata)
    with context.begin_transaction():
        context.run_migrations()
engine.dispose()
