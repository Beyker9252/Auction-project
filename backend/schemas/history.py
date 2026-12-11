from datetime import datetime
from typing import Optional
from pydantic import Field

from .base import BaseSchema
from .item import ItemShort, ItemDetail
from .user import UserUsername
from config import ID_PATTERN


class HistoryCreate(BaseSchema):
    item_id: str = Field(pattern=ID_PATTERN)
    seller_id: Optional[str] = Field(None, pattern=ID_PATTERN)
    buyer_id: Optional[str] = Field(None, pattern=ID_PATTERN)
    amount: int = Field(ge=0)


class HistorySlot(BaseSchema):
    id: int
    item: ItemShort
    #seller: Optional[UserUsername] = None
    #buyer: Optional[UserUsername] = None
    date: datetime
    amount: int


class HistorySlotDetail(BaseSchema):
    id: int
    item: ItemDetail
    seller: Optional[UserUsername] = None
    buyer: Optional[UserUsername] = None
    date: datetime
    amount: int


class PriceChartPoint(BaseSchema):
    date: datetime
    amount: int
