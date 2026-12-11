from typing import Optional
from pydantic import Field

from .base import BaseSchema
from .item_class import ItemClassRead


class GroupBase(BaseSchema):
    name: str = Field(min_length=1, max_length=50)


class GroupCreate(GroupBase):
    pass


class GroupUpdate(BaseSchema):
    name: Optional[str] = Field(None, min_length=1, max_length=50)


class GroupRead(GroupBase):
    id: int


class GroupWithClasses(GroupRead):
    item_class: list[ItemClassRead]


class GroupResponse(BaseSchema):
    items: list[GroupWithClasses]

