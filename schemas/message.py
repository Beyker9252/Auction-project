from typing import Optional
from pydantic import Field

from .base import BaseSchema


class MessageBase(BaseSchema):
    head: Optional[str] = Field(None, max_length=64)
    body: str = Field(min_length=1, max_length=255)


class MessageCreate(MessageBase):
    pass


class MessageUpdate(BaseSchema):
    head: Optional[str] = Field(None, max_length=64)
    body: Optional[str] = Field(None, min_length=1, max_length=255)


class MessageRead(MessageBase):
    id: int
