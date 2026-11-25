from datetime import datetime
from typing import Optional, Literal
from pydantic import Field, model_validator
from enum import IntEnum

from .base import BaseSchema
from .item import ItemRead, ItemFilterParams
from config import LotStatus, ID_PATTERN


class LotDuration(IntEnum):
    ONE_HOUR = 1
    SIX_HOURS = 6
    TWELVE_HOURS = 12
    TWENTY_FOUR_HOURS = 24


class LotCreate(BaseSchema):
    #item_id: str = Field(pattern=ID_PATTERN)
    inventory_id: int
    duration_hours: LotDuration = Field(
            default=LotDuration.TWELVE_HOURS,
            description="Время существования лота, ч"
    )
    bid_price: Optional[int] = Field(None, gt=0, description="Цена ставки")
    buyout_price: Optional[int] = Field(None, gt=0, description="Цена выкупа")

    @model_validator(mode="after")
    def validate_prices(self) -> "LotCreate":
        if self.bid_price is None and self.buyout_price is None:
            raise ValueError("Необходимо указать цену ставки или цену выкупа")
        if self.bid_price is not None and self.buyout_price is not None:
            if self.buyout_price <= self.bid_price:
                raise ValueError("Цена выкупа должна быть выше начальной ставки")
        return self
    @property
    def end_date(self) -> datetime:
        return datetime.now(timezone.utc) + timedelta(hours=self.duration_hours.value)


class LotBid(BaseSchema):
    bid_amount: int = Field(gt=0)


class LotRead(BaseSchema):
    id: int
    item: ItemRead
    seller_id: str
    bidder_id: Optional[str] = None
    status: LotStatus
    date: datetime
    bid_price: Optional[int] = None
    buyout_price: Optional[int] = None


class LotFilterParams(ItemFilterParams):
    sort_by: Literal["name", "date", "bid_price", "buyout_price"] = "name"
    sort_order: Literal["asc", "desc"] = "asc"
