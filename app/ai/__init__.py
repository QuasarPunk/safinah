from typing import Literal, Protocol
from uuid import UUID

from pydantic import BaseModel, Field, JsonValue


class Proposal(BaseModel):
    operation: Literal[
        "CREATE_ITEM",
        "UPDATE_ITEM",
        "DELETE_ITEM",
        "INCREASE_STOCK",
        "DECREASE_STOCK",
        "SET_STOCK",
        "MOVE_ITEM",
        "SEARCH_ITEMS",
        "GET_ITEM_DETAILS",
        "ADD_SOFTWARE",
        "REMOVE_SOFTWARE",
        "ADD_ATTACHMENT",
    ]
    data: dict[str, JsonValue] = Field(default_factory=dict)
    item_id: UUID | None = None
    missing: list[str] = Field(default_factory=list)
    matches: list[UUID] = Field(default_factory=list)
    confirmation_required: bool = True
    message: str


class AIProvider(Protocol):
    async def propose(
        self, instruction: str, images: tuple[bytes, ...] = ()
    ) -> list[Proposal]: ...
