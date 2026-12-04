from datetime import datetime
from typing import Optional
from pydantic import Field, computed_field, model_validator

from .base import BaseSchema
from .message import MessageRead


class NotificationRead(BaseSchema):
    id: int
    date: datetime
    has_read: bool
    message: MessageRead = Field(exclude=True)
    values: Optional[dict[str, str | float | int]] = Field(default=None, exclude=True)

    def _render(self, template: Optional[str]) -> Optional[str]:
        if not template or not self.values:
            return template
        try:
            return template.format(**self.values)
        except (KeyError, ValueError):
            # Если в словаре не хватило ключа, вернуть как есть
            return template

    @computed_field
    @property
    def title(self) -> Optional[str]:
        return self._render(self.message.head)

    @computed_field
    @property
    def text(self) -> str:
        return self._render(self.message.body) or ""


class NotificationBroadcast(BaseSchema):
    message_id: str = Field(max_length=64)
    values: Optional[dict[str, str | float | int]] = Field(default=None)
