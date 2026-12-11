from typing import Optional
from pydantic import Field

from .base import BaseSchema
from config import DEFAULT_COLOR, DEFAULT_WEIGHT


class RarityBase(BaseSchema):
    name: str = Field(min_length=1, max_length=50)
    color: str = Field(
        default=DEFAULT_COLOR,
        pattern=r"^#[0-9A-Fa-f]{6}$",
        description="HEX-код цвета в формате #RRGGBB"
    )


class RarityCreate(RarityBase):
    weight: int = Field(default=DEFAULT_WEIGHT, ge=0, description="Вес выпадения")


class RarityUpdate(BaseSchema):
    name: Optional[str] = Field(None, min_length=1, max_length=50)
    color: Optional[str] = Field(None, pattern=r"^#[0-9A-Fa-f]{6}$")
    weight: Optional[int] = Field(None, ge=0)


class RarityRead(RarityCreate):
    id: int


class RarityShort(RarityBase):
    id: int
