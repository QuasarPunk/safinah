from uuid import uuid4

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Column,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    Integer,
    Numeric,
    String,
    UniqueConstraint,
    Uuid,
    case,
    func,
    select,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB as JSON
from sqlalchemy.orm import DeclarativeBase, column_property


class Base(DeclarativeBase):
    id = Column(Uuid, primary_key=True, default=uuid4)


class Account(Base):
    __tablename__ = "accounts"
    username = Column(String, unique=True, nullable=False)
    must_change = Column(Boolean, nullable=False, default=False)
    alias = Column(String, unique=True, nullable=False)
    active = Column(Boolean, nullable=False, default=True)


class Workspace(Base):
    __tablename__ = "workspaces"
    name = Column(String, unique=True, nullable=False)


class Membership(Base):
    __tablename__ = "memberships"
    workspace_id = Column(Uuid, ForeignKey("workspaces.id"), nullable=False)
    account_id = Column(Uuid, ForeignKey("accounts.id"), nullable=False)
    role = Column(String, nullable=False)
    active = Column(Boolean, nullable=False, default=True)
    __table_args__ = (
        UniqueConstraint("workspace_id", "account_id"),
        CheckConstraint("role in ('admin','member')"),
    )


class Login(Base):
    __tablename__ = "sessions"
    digest = Column(String, unique=True, nullable=False)
    account_id = Column(Uuid, ForeignKey("accounts.id"), nullable=False)
    workspace_id = Column(Uuid, ForeignKey("workspaces.id"))
    expires = Column(DateTime(timezone=True), nullable=False)


class Attempt(Base):
    __tablename__ = "attempts"
    bucket = Column(String, unique=True, nullable=False)
    count = Column(Integer, nullable=False)
    expires = Column(DateTime(timezone=True), nullable=False)


class Scoped:
    workspace_id = Column(
        Uuid,
        ForeignKey("workspaces.id"),
        nullable=False,
        server_default=text("current_space()"),
    )


class Operation(Scoped, Base):
    __tablename__ = "operations"
    actor = Column(Uuid, ForeignKey("accounts.id"), nullable=False)
    token = Column(Uuid, nullable=False)
    __table_args__ = (UniqueConstraint("workspace_id", "actor", "token"),)


class Movement(Scoped, Base):
    __tablename__ = "inventory_movements"
    actor = Column(Uuid, ForeignKey("accounts.id"), nullable=False)
    username = Column(String, nullable=False)
    occurred = Column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    operation = Column(String, nullable=False)
    correlation = Column(Uuid, nullable=False)
    resource = Column(Uuid, nullable=False)
    label = Column(String, nullable=False)
    changes = Column(JSON, nullable=False)
    __table_args__ = (Index("movement_time", "workspace_id", "occurred"),)


def reference(table, optional=False):
    return Column(Uuid, nullable=optional, info={"target": table})


class Category(Scoped, Base):
    __tablename__ = "categories"
    name = Column(String, nullable=False)
    slug = Column(String, nullable=False)
    description = Column(String)
    parent_id = reference("categories", True)
    attribute_schema = Column(JSON(none_as_null=True))
    __table_args__ = (CheckConstraint("parent_id <> id"),)


class Location(Scoped, Base):
    __tablename__ = "locations"
    name = Column(String, nullable=False)
    description = Column(String)
    parent_id = reference("locations", True)
    __table_args__ = (CheckConstraint("parent_id <> id"),)


class Item(Scoped, Base):
    __tablename__ = "items"
    name = Column(String, nullable=False, index=True)
    category_id = reference("categories")
    location_id = reference("locations", True)
    brand = Column(String)
    model = Column(String)
    serial_number = Column(String)
    tracking_type = Column(String, nullable=False)
    quantity = Column(Numeric(15, 6), nullable=False)
    unit = Column(String, nullable=False)
    condition = Column(String, nullable=False)
    operational_status = Column(String, nullable=False)
    description = Column(String)
    specifications = Column(JSON, nullable=False)
    tags = Column(JSON, nullable=False)
    notes = Column(String)
    __table_args__ = (
        CheckConstraint(
            "quantity >= 0 AND (tracking_type <> 'individual' OR quantity = 1)"
        ),
        CheckConstraint("tracking_type IN ('individual','stock','consumable')"),
        CheckConstraint(
            "condition IN ('new','good','fair','poor','damaged','unknown')"
        ),
        CheckConstraint(
            "operational_status IN ('operational','defective','non_operational','maintenance','untested','unknown','not_applicable')"
        ),
    )

    @property
    def available(self):
        return self.free_quantity > 0

    @property
    def free_quantity(self):
        from decimal import Decimal

        return self.quantity - Decimal(self.assigned or 0) / 1000000


class Attachment(Scoped, Base):
    __tablename__ = "attachments"
    item_id = reference("items")
    original_filename = Column(String, nullable=False)
    stored_filename = Column(String, nullable=False, unique=True)
    relative_path = Column(String, nullable=False, unique=True)
    mime_type = Column(String, nullable=False)
    size_bytes = Column(Integer, nullable=False)
    description = Column(String)


class ItemRelation(Scoped, Base):
    __tablename__ = "item_relations"
    source_item_id = reference("items")
    target_item_id = reference("items")
    relation_type = Column(String, nullable=False)
    quantity = Column(Numeric(15, 6))
    notes = Column(String)
    __table_args__ = (
        CheckConstraint("source_item_id <> target_item_id"),
        CheckConstraint("quantity > 0"),
        CheckConstraint(
            "relation_type IN ('contains','installed_in','connected_to','accessory_of','component_of')"
        ),
        UniqueConstraint("source_item_id", "target_item_id", "relation_type"),
    )


class SoftwareInstallation(Scoped, Base):
    __tablename__ = "software_installations"
    item_id = reference("items")
    name = Column(String, nullable=False)
    vendor = Column(String)
    version = Column(String)
    notes = Column(String)


# Sum integral millionths to avoid floating-point drift in aggregation.
R = ItemRelation
component_id = case(
    (R.relation_type == "contains", R.target_item_id), else_=R.source_item_id
)
Item.assigned = column_property(
    select(func.coalesce(func.sum(R.quantity * 1000000), 0))
    .where(component_id == Item.id, R.relation_type != "connected_to")
    .correlate_except(R)
    .scalar_subquery()
)

for model in (Category, Location, Item, SoftwareInstallation, ItemRelation, Attachment):
    table = model.__table__
    table.append_constraint(UniqueConstraint("workspace_id", "id"))
    for col in table.c:
        if target := col.info.get("target"):
            table.append_constraint(
                ForeignKeyConstraint(
                    ["workspace_id", col.name],
                    [target + ".workspace_id", target + ".id"],
                    ondelete="RESTRICT",
                )
            )
            Index(f"{table.name}_{col.name}_idx", table.c.workspace_id, col)
for model in (Category, Location):
    Index(
        model.__tablename__ + "_siblings",
        model.workspace_id,
        model.parent_id,
        func.lower(model.name),
        unique=True,
        postgresql_nulls_not_distinct=True,
    )
Index("category_slug", Category.workspace_id, Category.slug, unique=True)
Index(
    "connected_pair",
    R.workspace_id,
    func.least(R.source_item_id, R.target_item_id),
    func.greatest(R.source_item_id, R.target_item_id),
    unique=True,
    postgresql_where=R.relation_type == "connected_to",
)
Index("item_stock", Item.workspace_id, Item.quantity)
