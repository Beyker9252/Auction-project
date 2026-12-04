import string
from typing import Optional
from pydantic import Field, field_validator

from .base import BaseSchema


def _validate_format_string(value: Optional[str]) -> Optional[str]:
    if value is None:
        return value
    try:
        list(string.Formatter().parse(value))
    except ValueError as e:
        raise ValueError(f"Некорректный синтаксис плейсхолдеров: {e}")
    return value


class MessageBase(BaseSchema):
    head: Optional[str] = Field(None, max_length=64)
    body: str = Field(min_length=1, max_length=255)

    @field_validator("head", "body")
    @classmethod
    def check_braces(cls, v: Optional[str]) -> Optional[str]:
        return _validate_format_string(v)


class MessageCreate(MessageBase):
    id: str = Field(
        min_length=2,
        max_length=64,
        pattern=r"^[A-Z0-9_]+$",
        description="Уникальный код шаблона (LOT_WON, GET_ITEM и т.д.)"
    )


class MessageUpdate(BaseSchema):
    head: Optional[str] = Field(None, max_length=64)
    body: Optional[str] = Field(None, min_length=1, max_length=255)

    @field_validator("head", "body")
    @classmethod
    def check_braces(cls, v: Optional[str]) -> Optional[str]:
        return _validate_format_string(v)


class MessageRead(MessageBase):
    id: str
