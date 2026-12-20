from decimal import Decimal
from typing import Annotated, Literal
from uuid import UUID

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    JsonValue,
    StringConstraints,
    create_model,
    model_validator,
)

from app.units import canonical, validate_amount

Text = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)
]
Status = Literal[
    "operational",
    "defective",
    "non_operational",
    "maintenance",
    "untested",
    "unknown",
    "not_applicable",
]
Condition = Literal["new", "good", "fair", "poor", "damaged", "unknown"]


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid", from_attributes=True, allow_inf_nan=False)


class LocationCreate(Input):
    name: Text
    description: str | None = None
    parent_id: UUID | None = None


class CategoryCreate(LocationCreate):
    slug: Annotated[Text, Field(pattern=r"^[a-z0-9]+(-[a-z0-9]+)*$")]
    attribute_schema: dict[str, JsonValue] | None = None


class ItemFields(Input):
    name: Text
    category_id: UUID
    location_id: UUID | None = None
    brand: Text | None = None
    model: Text | None = None
    serial_number: Text | None = None
    tracking_type: Literal["individual", "stock", "consumable"] = "individual"
    quantity: Annotated[Decimal, Field(ge=0, max_digits=15, decimal_places=6)] = (
        Decimal(1)
    )
    unit: Text = "unit"
    condition: Condition = "unknown"
    operational_status: Status = "unknown"
    description: str | None = None
    specifications: dict[Text, JsonValue] = Field(default_factory=dict)
    tags: list[Text] = Field(default_factory=list)
    notes: str | None = None


class ItemCreate(ItemFields):
    @model_validator(mode="after")
    def check_quantity(self):
        if self.tracking_type == "individual" and self.quantity != 1:
            raise ValueError("Un activo individual requiere cantidad 1")
        self.unit = canonical(self.unit)
        if self.unit.casefold() in {"gb", "tb", "mb", "gib", "tib"}:
            raise ValueError("Guardá la capacidad como atributo técnico")
        validate_amount(self.quantity, self.unit)
        return self


def partial(model):
    return create_model(
        model.__name__.replace("Create", "").replace("Fields", "") + "Patch",
        __base__=Input,
        **{
            key: (field.rebuild_annotation(), None)
            for key, field in model.model_fields.items()
        },
    )


ItemPatch = partial(ItemFields)
CategoryPatch = partial(CategoryCreate)
LocationPatch = partial(LocationCreate)


class ItemRead(ItemFields):
    free_quantity: Decimal
    id: UUID
    available: bool


class LocationRead(LocationCreate):
    id: UUID


class CategoryRead(CategoryCreate):
    id: UUID


class AttachmentRead(Input):
    id: UUID
    item_id: UUID
    original_filename: str
    mime_type: str
    size_bytes: int
    description: str | None
