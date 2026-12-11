from datetime import datetime
from typing import Optional, Literal
from pydantic import Field, model_validator
from enum import IntEnum

from .base import BaseSchema
from .item import ItemDetail, ItemFilterParams, ItemShort
from .user import UserDetail
#from config import LotStatus, ID_PATTERN


class LotDuration(IntEnum):
    ONE_HOUR = 1
    SIX_HOURS = 6
    TWELVE_HOURS = 12
    TWENTY_FOUR_HOURS = 24


class LotCreate(BaseSchema):
    #item_id: str = Field(pattern=ID_PATTERN)
    inventory_id: int = Field(ge=1)
    duration_hours: LotDuration = Field(
            default=LotDuration.TWELVE_HOURS,
            description="Время существования лота, ч"
    )
    bid_price: Optional[int] = Field(None, gt=0, description="Цена ставки")
    buyout_price: Optional[int] = Field(None, gt=0, description="Цена выкупа")

    @model_validator(mode="after")
    def validate_prices(self):
        if self.bid_price is None and self.buyout_price is None:
            raise ValueError("Необходимо указать начальную ставку или цену выкупа")
        if (
            self.bid_price is not None
            and self.buyout_price is not None
            and self.bid_price >= self.buyout_price
        ):
            raise ValueError("Начальная ставка должна быть строго меньше цены выкупа")
        return self


class LotBid(BaseSchema):
    bid_amount: int = Field(gt=0)


class LotFilterParams(ItemFilterParams):
    sort_by: Literal["name", "date", "bid_price", "buyout_price"] = "name"
    sort_order: Literal["asc", "desc"] = "asc"


class LotShort(BaseSchema):
    id: int
    item: ItemShort
    seller_username: str
    bidder_id: Optional[str] = None
    date: datetime
    bid_price: Optional[int] = None
    buyout_price: Optional[int] = None


class LotDetail(BaseSchema):
    id: int
    item: ItemDetail
    seller: UserDetail
    bidder_id: Optional[str] = None
    date: datetime
    bid_price: Optional[int] = None
    buyout_price: Optional[int] = None
