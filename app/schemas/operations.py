from decimal import Decimal
from typing import Annotated, Literal
from uuid import UUID

from pydantic import Field

from app.schemas import Input, Text, partial

Amount = Annotated[Decimal, Field(ge=0, max_digits=15, decimal_places=6)]
Positive = Annotated[Amount, Field(gt=0)]


class Adjustment(Input):
    quantity: Amount
    unit: Text | None = None
    expected: Amount | None = None


class Increase(Adjustment):
    quantity: Positive


class Decrease(Increase):
    pass


class Move(Input):
    location_id: UUID | None
    quantity: Positive | None = None
    unit: Text | None = None
    expected: Amount | None = None
    destination_expected: Amount | None = None
    independent: bool = False
    merge_id: UUID | None = None


class SoftwareCreate(Input):
    name: Text
    version: Text | None = None
    vendor: Text | None = None
    notes: str | None = None


class RelationCreate(Input):
    source_item_id: UUID
    target_item_id: UUID
    relation_type: Literal[
        "contains", "installed_in", "connected_to", "accessory_of", "component_of"
    ]
    quantity: Positive | None = None
    notes: str | None = None


SoftwarePatch = partial(SoftwareCreate)
RelationPatch = partial(RelationCreate)
