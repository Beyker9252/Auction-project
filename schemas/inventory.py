from typing import Optional
from pydantic import Field

from .base import BaseSchema
from .item import ItemRead
from .lot import LotRead
from config import ID_PATTERN

"""
class InventoryBase(BaseSchema):
    user_id: str = Field(pattern=ID_PATTERN)
    item_id: str = Field(pattern=ID_PATTERN)
    is_transferable: bool = Field(default=True)
    quantity: int = Field(default=1, ge=1, description="Количество предметов")

class InventoryUpdate(BaseSchema):
    is_transferable: Optional[bool] = None
    quantity: Optional[int] = Field(None, ge=1)

class InventoryRead(InventoryBase):
    id: int
"""

class InventoryItemRead(BaseSchema):
    id: int
    item: ItemRead
    #quantity: int = Field(gt=0)
    is_transferable: bool


class InventoryUserResponse(BaseSchema):
    active_lots: list[LotRead]
    items: list[InventoryItemRead]


class ItemUseResponse(BaseSchema):
    detail: str
    reward_item: Optional[ItemRead] = None
    added_balance: Optional[int] = None # Если активировать купон
    new_balance: int
