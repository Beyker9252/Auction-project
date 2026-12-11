from typing import List, Literal, Optional
from pydantic import Field, model_validator

from config import ID_PATTERN
from .base import BaseSchema
from .item import ItemShort, ItemDetail


class InventorySlot(BaseSchema):
    id: int
    item: ItemShort


class InventorySlotDetail(BaseSchema):
    id: int
    is_transferable: bool
    item: ItemDetail


class InventoryManageRequest(BaseSchema):
    action: Literal["add", "remove"]
    user_id: str = Field(pattern=ID_PATTERN)
    item_id: str = Field(pattern=ID_PATTERN)
    quantity: int = Field(default=1, ge=1)
    is_transferable: bool = Field(default=False)


class SlotTransferableUpdate(BaseSchema):
    is_transferable: bool
    quantity: int = Field(default=1, ge=1)


class UseItemResponse(BaseSchema):
    detail: str
    dropped_item: Optional[ItemShort] = None

"""
class InventoryList(BaseSchema):
    items: List[InventorySlot]

    @model_validator(mode="before")
    @classmethod
    def expand_quantities(cls, data):
        # Если передали напрямую list[Inventory] из SQLAlchemy
        if isinstance(data, list):
            expanded = []
            for row in data:
                qty = getattr(row, "quantity", 1)
                expanded.extend([row] * qty)
            return {"items": expanded}
        return data
"""
