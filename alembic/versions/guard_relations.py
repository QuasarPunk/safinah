"""Prevent symmetric and inverse duplicates."""

from alembic import op

revision = "guard_relations"
down_revision = "c30a5b40e959"


def upgrade():
    for event in ("INSERT", "UPDATE"):
        op.execute(f"""CREATE TRIGGER guard_{event} BEFORE {event} ON item_relations
  WHEN EXISTS (SELECT 1 FROM item_relations
    WHERE source_item_id=NEW.target_item_id AND target_item_id=NEW.source_item_id
    AND relation_type=CASE NEW.relation_type
      WHEN 'connected_to' THEN 'connected_to'
      WHEN 'contains' THEN 'component_of'
      WHEN 'component_of' THEN 'contains' END)
  BEGIN SELECT RAISE(ABORT,'Duplicate inverse relation'); END""")


def downgrade():
    for event in ("INSERT", "UPDATE"):
        op.execute(f"DROP TRIGGER guard_{event}")
