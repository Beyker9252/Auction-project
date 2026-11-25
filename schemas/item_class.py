from typing import Optional
from pydantic import Field

from .base import BaseSchema


class ItemClassBase(BaseSchema):
    name: str = Field(min_length=1, max_length=50)
    group_id: Optional[int] = Field(None, gt=0)


class ItemClassCreate(ItemClassBase):
    pass


class ItemClassUpdate(BaseSchema):
    name: Optional[str] = Field(None, min_length=1, max_length=50)
    group_id: Optional[int] = Field(None, gt=0)


class ItemClassRead(ItemClassBase):
    id: int
