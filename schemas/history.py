from datetime import datetime
from typing import Optional
from pydantic import Field, model_validator

from .base import BaseSchema
from .item import ItemShort
from .profile import ProfileRead
from config import ID_PATTERN


class HistoryRead(BaseSchema):
    id: int
    item: ItemShort
    seller: Optional[ProfileRead] = None
    buyer: Optional[ProfileRead] = None
    amount: int = Field(ge=0, description="Сумма сделки")
    date: datetime


class PriceChartPoint(BaseSchema):
    date: datetime
    amount: int
