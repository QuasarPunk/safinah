from uuid import uuid4

from sqlalchemy import (
    JSON,
    CheckConstraint,
    Column,
    ForeignKey,
    Integer,
    Numeric,
    String,
    UniqueConstraint,
    Uuid,
    case,
    cast,
    func,
    select,
)
from sqlalchemy.orm import DeclarativeBase, column_property


class Base(DeclarativeBase):
    id = Column(Uuid, primary_key=True, default=uuid4)


def reference(table, optional=False):
    return Column(
        Uuid,
        ForeignKey(
            table + ".id", ondelete="CASCADE" if table == "items" else "RESTRICT"
        ),
        nullable=optional,
    )


class Category(Base):
    __tablename__ = "categories"
    name = Column(String, nullable=False)
    slug = Column(String, nullable=False, unique=True)
    description = Column(String)
    parent_id = reference("categories", True)
    attribute_schema = Column(JSON(none_as_null=True))
    __table_args__ = (CheckConstraint("parent_id <> id"),)


class Location(Base):
    __tablename__ = "locations"
    name = Column(String, nullable=False)
    description = Column(String)
    parent_id = reference("locations", True)
    __table_args__ = (CheckConstraint("parent_id <> id"),)


class Item(Base):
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


class Attachment(Base):
    __tablename__ = "attachments"
    item_id = reference("items")
    original_filename = Column(String, nullable=False)
    stored_filename = Column(String, nullable=False, unique=True)
    relative_path = Column(String, nullable=False, unique=True)
    mime_type = Column(String, nullable=False)
    size_bytes = Column(Integer, nullable=False)
    description = Column(String)


class ItemRelation(Base):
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


class SoftwareInstallation(Base):
    __tablename__ = "software_installations"
    item_id = reference("items")
    name = Column(String, nullable=False)
    vendor = Column(String)
    version = Column(String)
    notes = Column(String)


# Sum integral millionths to avoid floating-point drift in SQLite aggregation.
R = ItemRelation
component_id = case(
    (R.relation_type == "contains", R.target_item_id), else_=R.source_item_id
)
Item.assigned = column_property(
    select(func.coalesce(func.sum(cast(func.round(R.quantity * 1000000), Integer)), 0))
    .where(component_id == Item.id, R.relation_type != "connected_to")
    .correlate_except(R)
    .scalar_subquery()
)
