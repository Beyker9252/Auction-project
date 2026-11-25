from datetime import datetime
from typing import Optional
from pydantic import Field, computed_field

from .base import BaseSchema
from config import ID_PATTERN


class MessageRead(BaseSchema):
    head: str
    body: str


class NotificationRead(BaseSchema):
    id: int
    date: datetime
    has_read: bool
    message: MessageRead = Field(exclude=True)
    values: Optional[dict[str, str | float | int]] = Field(default=None, exclude=True)

    @computed_field
    @property
    def title(self) -> str:
        return self.message.head

    @computed_field
    @property
    def text(self) -> str:
        if not self.values:
            return self.message.body
        try:
            return self.message.body.format(**self.values)
        except KeyError:
            return self.message.body


class NotificationMarkRead(BaseSchema):
    notification_ids: Optional[list[int]] = None
    read_all: bool = False
